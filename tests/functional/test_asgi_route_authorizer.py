# Copyright 2026-present Orbit Contributors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Exercise route authorization through the public ASGI boundary."""

from orbit_testing import TestClient

from orbit import Application, ApplicationConfig
from orbit.asgi import ASGIApplication, Request, Response
from orbit.errors import ErrorCategory, OrbitProblem, SecurityError
from orbit.security import Identity, Principal, RouteAuthorizer


class StaticAuthenticator:
    """Return one deterministic principal for an in-process request."""

    async def authenticate(self, request: Request) -> Principal:
        return Principal(identity=Identity(subject="operator", provider="test"), roles={"read"})


class RecordingAuthorizer:
    """Record route authorization inputs and grant access to the test principal."""

    def __init__(self) -> None:
        self.calls: list[tuple[Principal | None, frozenset[str]]] = []

    async def authorize_roles(
        self, principal: Principal | None, required_roles: frozenset[str]
    ) -> None:
        self.calls.append((principal, required_roles))
        if principal is None or not required_roles.issubset(principal.roles):
            raise SecurityError(
                OrbitProblem(
                    code="security.forbidden",
                    message="The current principal is not authorized for this operation.",
                    category=ErrorCategory.SECURITY,
                )
            )


async def test_asgi_delegates_route_roles_to_the_configured_authorizer() -> None:
    """The configured policy package receives Core's authenticated principal and role set."""
    application = Application(ApplicationConfig(name="route-authorizer"))
    authorizer = RecordingAuthorizer()
    assert isinstance(authorizer, RouteAuthorizer)

    @application.router.route("/private", name="private", roles=frozenset({"read"}))
    async def private(request: Request) -> Response:
        return Response.text("allowed")

    asgi = ASGIApplication(
        application,
        authenticator=StaticAuthenticator(),
        authorizer=authorizer,
    )
    async with TestClient(asgi) as client:
        response = await client.request("GET", "/private")

    assert response.status == 200
    assert response.body == b"allowed"
    assert authorizer.calls[0][0] == Principal(
        identity=Identity(subject="operator", provider="test"), roles={"read"}
    )
    assert authorizer.calls[0][1] == frozenset({"read"})


async def test_asgi_returns_forbidden_when_route_authorizer_denies() -> None:
    """A policy denial uses Core's standard bounded security response."""
    application = Application(ApplicationConfig(name="route-authorizer-denied"))

    @application.router.route("/private", name="private", roles=frozenset({"write"}))
    async def private(request: Request) -> Response:
        return Response.text("unreachable")

    asgi = ASGIApplication(
        application,
        authenticator=StaticAuthenticator(),
        authorizer=RecordingAuthorizer(),
    )
    async with TestClient(asgi) as client:
        response = await client.request("GET", "/private")

    assert response.status == 403
    assert response.json()["code"] == "security.forbidden"

# ADR 0020: Route authorizer contract for optional identity packages

- Status: Accepted
- Date: 2026-12-23

## Context

Core owns route metadata and the ASGI request boundary. Optional identity packages own concrete
authentication and authorization behavior. `orbit-auth` defines a role authorizer that cannot be
passed to `ASGIApplication`, because Core previously had no public route-authorizer contract. This
left an application integration documented by the capability package unusable even though its
policy implementation was separately installable.

## Decision

Core publishes the `RouteAuthorizer` protocol in `orbit.security` and accepts an optional
implementation in `ASGIApplication`. For a matched route with required roles, Core invokes that
implementation with the task-local verified principal and the immutable route-role set. The call
remains inside the request timeout. When no implementation is configured, Core keeps its existing
deny-by-default `require_roles` behavior.

An authorizer returns normally to allow access and raises Core's `SecurityError` to deny access.
The ASGI boundary maps that denial to the existing bounded 403 response. The authorizer does not
replace authentication, request lifecycle, route metadata, or Core's error handling.

## Alternatives considered

- **Make every identity package depend on Core's concrete `PolicyEngine`:** rejected because
  concrete policy behavior belongs to optional identity packages and may vary by application.
- **Put route-role evaluation in CLI or middleware packages:** rejected because it is part of the
  request authorization boundary and must run before route handlers for every host.
- **Keep route roles bound to Core's built-in check only:** rejected because it prevents optional
  authorization packages from implementing Core's already-published route role metadata.

## Consequences and migration

- Existing applications retain the same built-in route-role behavior when they omit `authorizer`.
- Identity packages can implement the protocol and pass it explicitly during ASGI composition.
- `ASGIApplication` constructor typing and the public security export list gain one optional
  contract; the constructor argument is keyword-only and does not change existing calls.
- An implementation must keep its decision bounded and must raise `SecurityError` for a deny
  result. Provider exceptions must be normalized by the owning package before reaching Core.
- Public integration tests should exercise the configured authenticator, route authorizer, and
  protected route together using deterministic local principals.

## Evidence

- `tests/functional/test_asgi_route_authorizer.py`
- `tests/unit/test_hosting_config.py`
- `tests/unit/test_public_api.py`
- `docs/runtime/asgi.md`

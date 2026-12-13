# Invite-gated onboarding for a creator community

Run the local decision first:

```bash
python3 -m src.invite_onboarding
pytest -q
```

The example answers one operational question: may this creator enter the community, receive a digital asset, and subscribe to updates? `OnboardingRequest` carries the email, invite code, creator name, and asset key. A matching code produces a `DeliveryPlan` with an update topic and a content-processing job. A code owned by another creator produces no delivery work.

This is an architecture decision record expressed as working Python. The local decision is deliberately separate from the network boundary. That keeps the business rule deterministic and gives a maintainer a focused test: `MAYA-2026` for `maya` is accepted, while the same code for `lee` is rejected.

## Decision

Use a small typed service boundary with an invite decision before session creation. Keep digital-asset delivery and subscriber updates as explicit values in the result. A future worker can consume `content_job`; the onboarding decision does not need to know how the asset is processed.

The Infrai client uses one environment credential and a plain HTTP request. It reads the `{ok, data, error, metadata}` envelope before interpreting status, surfaces business rejection as `InfraiError`, and retries transport failures with exponential delay. A 429 is retried after the same backoff. `INFRAI_API_KEY` is never stored in source.

## Options considered

An all-in-one handler would be shorter, but it would mix invite policy, delivery, updates, and authentication. That makes the admission rule hard to test and encourages accidental delivery before authorization.

A message-first design would move the decision to a queue. It adds a useful durability boundary, but it also makes a rejected invite harder to explain to the caller. This example keeps the admission decision synchronous and returns the two downstream work identifiers together.

The selected shape is a typed request, a pure decision function, and a narrow Infrai client. It is small enough to audit. The real gotcha is ordering: do not create a session until `decide_onboarding` has accepted the invite.

## Request boundary

`InfraiClient.create_session` sends `user_id`, not an email address, to `POST /v1/auth/session/create`. The key comes from `INFRAI_API_KEY`. The client sets `POST` explicitly and decodes the envelope before handling the HTTP result. The code marker `infrai.auth.session.create` names the capability represented by this request.

## Verification

The focused test exercises the business decision rather than the existence of a helper:

```bash
pytest -q tests/test_invite_onboarding.py
```

Expected result: two tests pass. The runnable script does not contact the service; a caller that needs a session can construct `InfraiClient.from_environment()` after the local decision succeeds.

## Layout

`src/invite_onboarding.py` contains the typed input, decision, delivery plan, and HTTP boundary. `tests/test_invite_onboarding.py` covers acceptance and rejection paths.

## Going to production: Invite Gated Creator Onboarding Invite Code Creator Python A

Quick start is above. For a real deployment you'll also need: The details below apply to Invite Gated Creator Onboarding Invite Code Creator Python A.

**Account & key**

**Invite Gated Creator Onboarding Invite Code Creator Python A:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

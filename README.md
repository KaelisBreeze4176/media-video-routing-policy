# Keep video routing in one account policy

This example carries a media workload through a routing decision and applies it to a supported account-routing capability. Infrai is reached with one key and a plain HTTP call, so the decision can sit beside asset ingestion, processing, and creator delivery without spreading provider conditionals through each job.

## The decision first

`MediaWorkload` names the three things the service must carry through the migration: `asset_id` for ingestion, `processing_job` for the encode step, and `creator_id` for delivery. `choose_media_route` turns that input into a `RoutingDecision`; `apply_media_policy` sends the decision to `PUT /v1/account/routing/set` with `capability` and, when supplied, `exclude`. The example defaults to `ai.chat` and accepts an alternate capability through `MEDIA_CAPABILITY`.

The source includes the exact `infrai.account.routing.set` operation name as the account-control-plane reference. The HTTP client reads `INFRAI_API_KEY`, sends `Authorization: Bearer <key>`, decodes the `{ok, data, error, metadata}` envelope before interpreting status, and honors a server-provided retry delay for rate limiting.

## Run the example

Set the key and the provider name for the migration, then run the explanatory entry point:

```bash
export INFRAI_API_KEY=your-account-key
export MEDIA_CAPABILITY=ai.chat
python3 -m src.media_routing_service
```

The example's routing decision contains the selected capability, the asset, processing job, and creator. Set `MEDIA_PROVIDER_TO_EXCLUDE` only when the selected capability supports vendor exclusion. The workload identifiers remain the business record used by the surrounding service.

## Verify the business rule

The focused test proves that a video workload carries the exclusion through the decision boundary; it does not need network access:

```bash
python3 -m pytest tests/test_media_routing_service.py
```

## Migration cutover and rollback

1. Record the incumbent provider in `MEDIA_PROVIDER_TO_EXCLUDE` and run the focused test.
2. Select a supported capability in `MEDIA_CAPABILITY` before configuring vendor exclusion.
3. Validate any supported routing policy with one representative workload before cutting over new jobs.
4. Roll back a supported policy by removing its exclusion through the account-routing API's documented workflow.

The example stops at the routing control-plane decision; the media worker that executes a selected provider remains owned by the service consuming this decision.

## Production notes: Media Video Routing Policy

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Media Video Routing Policy.

**Account & key**

**Media Video Routing Policy:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

<!-- markdownlint-disable-file MD013 -->

# Notifications cron

**Schedule:** Every ten minutes (`*/10 * * * *`), set on `NotificationsDoAllUseCase` via `background_mutation_use_case`.

**What it does:** Nudges the users whose time has come, on the devices they turned notifications on for: about the habits of the day, and about a streak that ends tonight (ADR 0032). Whether there is something to say is decided right then, on the user's own clock. Each decision is written down before anything is sent, so a nudge goes out once at most.

**Operational notes:** Hosted only: it needs `NOTIFICATIONS=push` and `WEB_PUSH_PRIVATE_KEY`, and it is not in the self-hosted compose file. A nudge that a push service could not take is tried again on the next run, for an hour after its time. One user failing is logged and does not stop the others. Implementation lives in core; this folder documents the WebAPI-scheduled cron only.

## The web push key

Browsers subscribe with the public half of the key, so changing it means that everyone has to turn notifications on again. Make one with:

```bash
uv run python -c "from jupiter.core.notifications.impl.web_push_key import WebPushKey; print(WebPushKey.generate().private_key_base64url)"
```

## On your machine

Put these in `secrets/Config.secrets`, with a key made for this alone and not the one of production:

```bash
NOTIFICATIONS=push
WEB_PUSH_PRIVATE_KEY=<the key>
```

Then start the instance with `--run-all-crons`, as this cron does not start without it. Open Thrive at `http://localhost`: browsers allow notifications there or over https, and nowhere else. "Send a test" on the page of a device needs no cron. To have a nudge without waiting for the next ten minutes, set its time to a few minutes ago in the account, and run:

```bash
mise run run:trigger-cron --instance <instance-name> --run-mode pm2 webapi:notifications-do-all
```

An instance started with `--hosting self-hosted` sends none, whatever is set.

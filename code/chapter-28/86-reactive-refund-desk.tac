Inbox {
    sources = {"email", "heartbeat"},
    dedupe_by = "id",
    when_nothing_matches = "archive",
    conflict = "all"
}

Outbox {
    channels = { email = {pace = "1m"} }
}

On.event "urgent_escalation" {
    source = "email",
    when = all_of(
        contains_any_ignoring_case("subject", {"chargeback", "lawyer", "urgent"}),
        never(ends_with_ignoring_case("from", "@example.com"))
    ),
    handle = function(event)
        Outbox.send {
            channel = "email",
            id = "escalation-" .. event.id,
            to = "duty-manager@example.com",
            body = "Urgent message from " .. event.from .. ": " .. event.subject
        }
        return Stop
    end
}

On.event "refund_request" {
    source = "email",
    when = any_of(
        contains_any_ignoring_case("subject", {"refund", "money back"}),
        starts_with_ignoring_case("subject", "re: refund")
    ),
    handle = function(event)
        Outbox.send {
            channel = "email",
            id = "refund-reply-" .. event.id,
            to = event.from,
            body = "Thanks for writing. We have started your refund and will confirm shortly."
        }
    end
}

On.timer "morning_digest" {
    every = "1d", at = "08:00", timezone = "America/Los_Angeles",
    handle = function(timer)
        local overnight_archived_events = Inbox.archived({since = timer.last_fired})
        Outbox.send {
            channel = "email",
            id = "digest-" .. timer.scheduled_for,
            to = "support-lead@example.com",
            body = "Unmatched messages since the last digest: " .. #overnight_archived_events
        }
    end
}

On.silence "mail_feed_went_quiet" {
    source = "heartbeat",
    after = "15m",
    handle = function(silence)
        Outbox.send {
            channel = "email",
            id = "silence-" .. silence.scheduled_for,
            to = "ops@example.com",
            body = "No heartbeat for " .. silence.quiet_for
        }
    end
}

Procedure { mode = "reactive" }

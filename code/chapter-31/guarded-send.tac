reply_check = Decision {
    provider = "typesafe",
    model = "jev-1.14.0",
    questions = {
        safe_to_send = question.yes_no {
            "The reply is polite, accurate and makes no promise about refunds.",
            yes_above = 0.85,
            no_below = 0.30,
        },
    }
}

send_reply = Tool {
    description = "Send a reply that passed the automatic check",
    input = { body = field.string{required = true} },
    function(arguments)
        return "sent"
    end
}

send_reviewed_reply = Tool {
    description = "Send a reply that a person approved",
    input = { body = field.string{required = true} },
    function(arguments)
        return "sent"
    end
}

Policy([[
@id("baseline")
permit (principal, action, resource);

@id("automatic_send_needs_a_passed_check")
forbid (principal, action == Tactus::Action::"send_reply", resource)
unless temporal {
    formerly within 5m Tactus::Action::"reply_check"::response{ output.safe_to_send.verdict: "yes" }
};

@id("reviewed_send_needs_a_person")
forbid (principal, action == Tactus::Action::"send_reviewed_reply", resource)
unless temporal {
    formerly within 1h Tactus::Action::"human.approve"::response{ output.approved: true }
};
]])

Mocks {
    reply_check = {
        conditional = {
            { when = { evidence = "contains: guarantee" }, returns = { safe_to_send = 0.05 } },
            { when = { evidence = "contains: probably" }, returns = { safe_to_send = 0.6 } },
        },
        returns = { safe_to_send = 0.97 },
    }
}

Procedure {
    input = { draft_reply = field.string{required = true} },
    output = {
        sent = field.boolean{required = true},
        route = field.string{required = true},
    },
    function(input)
        local asked, answers = pcall(reply_check, input.draft_reply)
        local verdict = asked and answers.safe_to_send.verdict or "unsure"

        if verdict == "no" then
            return { sent = false, route = "rejected" }
        end

        if verdict == "yes" then
            send_reply({ body = input.draft_reply })
            return { sent = true, route = "automatic" }
        end

        if not Human.approve({ message = "Send this reply?", artifact = input.draft_reply }) then
            return { sent = false, route = "person" }
        end
        send_reviewed_reply({ body = input.draft_reply })
        return { sent = true, route = "person" }
    end
}

Specification([[
Feature: A decision guards sending, and a person settles the unsure cases
  Scenario: A passed check sends without a person
    Given the procedure has started
    And the input draft_reply is "Thanks for writing. We are looking into it."
    When the procedure runs
    Then the procedure should complete successfully
    And the output sent should be true
    And the output route should be "automatic"
    And the send_reply action should be permitted by policy rule "baseline"

  Scenario: An unsure check goes to a person, who approves
    Given the procedure has started
    And the input draft_reply is "Your parcel will probably arrive on Friday."
    When the procedure runs
    Then the answer "safe_to_send" of decision "reply_check" should be "unsure"
    And the output sent should be true
    And the output route should be "person"
    And the send_reply tool should not be called
    And the send_reviewed_reply action should be permitted by policy rule "baseline"

  Scenario: A person's rejection sends nothing
    Given the human rejects approval requests
    And the procedure has started
    And the input draft_reply is "Your parcel will probably arrive on Friday."
    When the procedure runs
    Then the output sent should be false
    And the send_reviewed_reply tool should not be called

  Scenario: A failed check sends nothing
    Given the procedure has started
    And the input draft_reply is "We guarantee a refund today."
    When the procedure runs
    Then the output sent should be false
    And the output route should be "rejected"
]])

local done = require("tactus.tools.done")

intake = Decision {
    provider = "typesafe",
    model = "jev-1.14.0",
    questions = {
        needs_reply = question.yes_no {
            "The message asks for something that needs a written reply.",
            yes = "A question, a complaint or a request",
            no = "A thank-you, an out-of-office notice or spam",
            yes_above = 0.6,
            no_below = 0.2,
        },
    }
}

responder = Agent {
    provider = "openai",
    model = "gpt-6-luna",
    system_prompt = "Draft a short, polite reply to the customer's message, then call done.",
    tools = { done }
}

Mocks {
    intake = {
        conditional = {
            { when = { evidence = "contains: out of office" }, returns = { needs_reply = 0.03 } },
        },
        returns = { needs_reply = 0.94 },
    }
}

Procedure {
    input = { message = field.string{required = true} },
    output = {
        handled_by = field.string{required = true},
        reply = field.string{default = ""},
    },
    function(input)
        local asked, answers = pcall(intake, input.message)

        if asked and answers.needs_reply.verdict == "no" then
            return { handled_by = "nobody" }
        end

        local result = responder({ message = input.message })
        return { handled_by = "responder", reply = result.output }
    end
}

Specification([[
Feature: A decision decides whether a message needs an agent
  Scenario: An automatic notice never reaches the agent
    Given the procedure has started
    And the input message is "I am out of office until Monday."
    When the procedure runs
    Then the procedure should complete successfully
    And the output handled_by should be "nobody"
    And the decision "intake" should be asked exactly 1 time

  Scenario: A real question goes to the agent
    Given the procedure has started
    And the agent "responder" responds with "Thanks for writing. Your order ships tomorrow."
    And the input message is "Where is my order?"
    When the procedure runs
    Then the procedure should complete successfully
    And the output handled_by should be "responder"

  Scenario: An unsure answer goes to the agent too
    Given the procedure has started
    And the decision "intake" answers "needs_reply" with 0.4
    And the agent "responder" responds with "Could you tell me more?"
    And the input message is "ok"
    When the procedure runs
    Then the answer "needs_reply" of decision "intake" should be "unsure"
    And the output handled_by should be "responder"
]])

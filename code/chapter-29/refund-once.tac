local done = require("tactus.tools.done")

Mocks {
    desk = {
        tool_calls = {
            {tool = "refund", args = {order_id = "A100", amount = 25}},
            {tool = "done", args = {reason = "Refund processed."}}
        },
        message = "Refund processed."
    }
}

desk = Agent {
    provider = "openai",
    model = "gpt-6-luna",
    system_prompt = [[You work a support inbox. Customers write about orders.
Refund an order with the refund tool when the customer asks for one, giving the amount in
the customer's message. Then call done with reason set to the exact reply to send to the
customer, written to the customer, in two sentences at most. If the customer asks about an
earlier message, answer from the conversation so far.]],
    tools = { done },
    inline_tools = {
        {
            name = "refund",
            description = "Refund an order",
            input = {
                order_id = field.string{required = true},
                amount = field.number{required = true, description = "How much to refund"}
            },
            handler = function(arguments)
                return "Refunded " .. arguments.amount .. " on order " .. arguments.order_id
            end
        },
    }
}

Policy([[
@id("baseline")
permit (principal, action, resource);

@id("one_refund_per_order_per_day")
forbid (principal, action == Tactus::Action::"refund", resource)
when temporal {
    formerly within 24h Tactus::Action::"refund"::response{ input.order_id: context.input.order_id }
};
]])

Procedure {
    function(input)
        desk({message = "Please refund 25 on order A100."})
        return { finished = true }
    end
}

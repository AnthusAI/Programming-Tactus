Procedure {
    input = {
        topic = field.string{required = true},
        cooling_off_until = field.string{default = "2030-01-01T00:00:00Z"}
    },
    output = {
        approved = field.boolean{required = true},
        announcement = field.string{required = true}
    },
    function(input)
        local draft_turn = drafter({message = "Draft a two sentence announcement about: " .. input.topic})
        local draft = tostring(draft_turn.output)

        local approved = Human.approve({
            message = "Publish this announcement? " .. draft,
            timeout = 86400,
            default = false
        })

        if not approved then
            return { approved = false, announcement = "" }
        end

        Procedure.defer({
            key = "cooling-off",
            resume_at = input.cooling_off_until,
            reason = "wait out the cooling-off period before publishing"
        })

        return { approved = true, announcement = draft }
    end
}

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { stepUtils } from "@od19_user_guide_tours/tours/tour_utils";
import { markup } from "@odoo/owl";

/**
 * OD19 AI Assistant Tour
 *
 * Walks the user through the self-hosted AI Assistant application
 * (od19_ai_assistant — "AI Assistant"):
 *  1. Open the "AI Assistant" app and browse past conversations
 *  2. Start a new conversation and type a question
 *  3. Send it with the send button ("Ask AI")
 *  4. Read the answer in the conversation panel (or the error status when the
 *     endpoint is not reachable)
 *
 * The conversation panel is rendered as a list of messages on current
 * versions (message_ids) and as a plain answer/error field on older ones, so
 * the steps that point at the reply accept either layout.
 */
registry.category("web_tour.tours").add("od19_ai_assistant_tour", {
    url: "/odoo",
    steps: () => [
        ...stepUtils.goToAppSteps(
            "od19_ai_assistant.menu_od19_ai_root",
            markup(_t("Let's try the <b>AI Assistant</b> that runs on your own machine/server"))
        ),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "This list stores all <b>Conversation History</b>: creation date, user, " +
                "<b>Status</b> (Success/Error) and the model used"
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_list_button_add",
            content: markup(_t("Click <b>New</b> to start a new conversation")),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='prompt'] textarea",
            content: markup(_t("Type the <b>question</b> you want to ask the AI Assistant")),
            run: "edit " + _t("Summarize the outstanding balance of major customers"),
        },
        {
            trigger: "button[name='action_ask']",
            content: markup(_t(
                "Click the <b>Ask AI</b> button to send the question to the AI backend " +
                "(Ollama or an OpenAI-compatible endpoint)"
            )),
            tooltipPosition: "bottom",
            run: "click",
        },
        {
            trigger: ".o_field_widget[name='state']",
            content: markup(_t(
                "The status changes to <b>Done</b> when the answer arrives " +
                "or <b>Error</b> if the backend is unreachable"
            )),
            tooltipPosition: "bottom",
        },
        {
            trigger: ".o_field_widget[name='message_ids'], .o_field_widget[name='response'], .o_field_widget[name='error_message']",
            content: markup(_t(
                "The <b>answer</b> is shown in the conversation panel (each message is labelled <b>User / Assistant / Tool</b>) " +
                "and the <b>error message</b> appears when the endpoint is misconfigured — you can fix it in General Settings → AI Assistant"
            )),
            tooltipPosition: "bottom",
        },
        ...stepUtils.discardForm(),
        {
            trigger: ".o_list_renderer",
            content: markup(_t(
                "That's the <b>AI Assistant</b> tour! Start a conversation, type a question and send it " +
                "to get an answer from the on-premise model"
            )),
            run: "click",
        },
    ],
});

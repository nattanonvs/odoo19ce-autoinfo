# Copyright 2026 OD19
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl-3.0)

from odoo import api, fields, models

from .od19_ai_assistant import PROVIDER_PRESETS


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    od19_ai_provider = fields.Selection(
        selection=[
            ("ollama", "Ollama (ในเครื่อง)"),
            ("groq", "Groq (คลาวด์ฟรี)"),
            ("custom", "กำหนดเอง (OpenAI-compatible)"),
        ],
        string="AI Provider",
        config_parameter="od19_ai.provider",
        default="ollama",
        help="Select a provider to auto-fill the address (Base URL) and default model, then edit as needed. Ollama runs free/on-premises; Groq offers a free cloud quota",
    )
    od19_ai_base_url = fields.Char(
        string="AI Base URL",
        config_parameter="od19_ai.base_url",
        default="http://localhost:11434/v1",
        help="Endpoint supporting the OpenAI API, e.g. http://localhost:11434/v1 (Ollama), https://api.groq.com/openai/v1 (Groq).",
    )
    od19_ai_model = fields.Char(
        string="AI Model",
        config_parameter="od19_ai.model",
        default="qwen2.5:7b",
        help="Model name served by the endpoint, e.g. qwen2.5:7b, typhoon, llama3.1, gemini-2.0-flash.",
    )
    od19_ai_api_key = fields.Char(
        string="API Key",
        config_parameter="od19_ai.api_key",
        groups="base.group_system",
        help="Can be left blank if using Ollama running on-premises",
    )
    od19_ai_timeout = fields.Integer(
        string="Timeout (seconds)",
        config_parameter="od19_ai.timeout",
        default=60,
    )
    od19_ai_temperature = fields.Float(
        string="Response Temperature",
        config_parameter="od19_ai.temperature",
        default=0.2,
        digits=(3, 2),
        help="Creativity of the response; the lower it is, the more it adheres to real data and gives consistent results. Recommended 0.1-0.3 for accounting/ERP data tasks (0 = most deterministic)",
    )
    od19_ai_system_prompt = fields.Char(
        string="System Prompt",
        config_parameter="od19_ai.system_prompt",
        default="คุณคือผู้ช่วยอัจฉริยะของระบบ ERP บัญชีไทย (Odoo 19) "
        "ช่วยผู้ใช้เรื่องการใช้งานระบบ การบัญชี และการวิเคราะห์ข้อมูลธุรกิจ "
        "ด้วยความเป็นมืออาชีพ ถูกต้อง และเป็นมิตร",
        help="Define the primary role/persona of the AI Assistant (analytical and accuracy guidance is always added automatically)",
    )
    od19_ai_capability_mode = fields.Selection(
        selection=[
            ("read_only", "อ่านเท่านั้น (A)"),
            ("read_draft", "อ่าน + ร่างเอกสาร (B)"),
        ],
        string="AI Assistant Mode (System Default)",
        config_parameter="od19_ai.capability_mode",
        default="read_only",
        help="Default AI Assistant mode for new users: read_only = read data only; read_draft = read + propose document drafts (must always confirm before actually creating)",
    )

    @api.onchange("od19_ai_provider")
    def _onchange_od19_ai_provider(self):
        """Prefill the endpoint/model from the selected provider preset.

        Existing custom values are preserved: only a blank value or a value
        copied from another preset is replaced.
        """
        preset = PROVIDER_PRESETS.get(self.od19_ai_provider)
        if not preset:
            return
        known_urls = {item["base_url"] for item in PROVIDER_PRESETS.values()}
        known_models = {item["model"] for item in PROVIDER_PRESETS.values()}
        if not self.od19_ai_base_url or self.od19_ai_base_url in known_urls:
            self.od19_ai_base_url = preset["base_url"]
        if not self.od19_ai_model or self.od19_ai_model in known_models:
            self.od19_ai_model = preset["model"]

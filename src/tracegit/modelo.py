"""Carga y ejecución del modelo TraceGit en una GPU de Colab."""
from contextlib import nullcontext


MODELO_BASE = {
    "repo": "google/gemma-4-E2B-it",
    "revision": "4adf15748de9e1a0097b6274cee9c15836c41c37",
}
ADAPTADOR_V2 = {
    "repo": "brenpc/tracegit-gemma4-e2b-lora-v2",
    "revision": "3cb97ea4a1c70e588c4891eddba3bf92db0f9ef4",
}


class Gemma4:
    def __init__(self):
        import torch
        from peft import PeftModel
        from transformers import AutoModelForMultimodalLM, AutoTokenizer, BitsAndBytesConfig

        if not torch.cuda.is_available():
            raise RuntimeError("El backend requiere una GPU Colab T4 activa.")
        if torch.cuda.mem_get_info()[0] / 2**30 < 11:
            raise RuntimeError("Se requieren al menos 11 GB libres en la GPU para cargar Gemma 4.")

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODELO_BASE["repo"], revision=MODELO_BASE["revision"])
        if self.tokenizer.chat_template is None:
            from transformers import AutoProcessor

            self.tokenizer.chat_template = AutoProcessor.from_pretrained(
                MODELO_BASE["repo"], revision=MODELO_BASE["revision"]
            ).chat_template

        fin = {self.tokenizer.eos_token_id, self.tokenizer.convert_tokens_to_ids("<turn|>")}
        self.fin = [token_id for token_id in fin if token_id is not None and token_id >= 0]
        cuantizacion = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.float16,
            llm_int8_skip_modules=["vision_tower", "audio_tower", "embed_vision", "embed_audio", "lm_head"],
        )
        base = AutoModelForMultimodalLM.from_pretrained(
            MODELO_BASE["repo"],
            revision=MODELO_BASE["revision"],
            quantization_config=cuantizacion,
            dtype=torch.float16,
            device_map={"": 0},
        )
        self.model = PeftModel.from_pretrained(
            base, ADAPTADOR_V2["repo"], revision=ADAPTADOR_V2["revision"]
        )
        self.model.eval()

    def generar(self, mensajes: list[dict], max_nuevos: int, usar_adaptador: bool = True) -> str:
        texto = self.tokenizer.apply_chat_template(
            mensajes, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        entrada = self.tokenizer(texto, return_tensors="pt", add_special_tokens=False).to(self.model.device)
        entrada.pop("token_type_ids", None)
        contexto = nullcontext() if usar_adaptador else self.model.disable_adapter()
        with self.torch.inference_mode(), contexto:
            salida = self.model.generate(
                **entrada,
                max_new_tokens=max_nuevos,
                do_sample=False,
                use_cache=True,
                eos_token_id=self.fin,
                pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
            )
        return self.tokenizer.decode(
            salida[0][entrada["input_ids"].shape[1]:], skip_special_tokens=True
        ).strip()

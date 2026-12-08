"""
Testes automatizados para validação de prompts.
"""
import pytest
import yaml
import re
import sys
from pathlib import Path

# Adicionar src ao path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from utils import validate_prompt_structure

def load_prompts(file_path: str):
    """Carrega prompts do arquivo YAML."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


@pytest.fixture
def prompt_data():
    """Carrega o prompt v2 a partir da localização deste arquivo de testes."""
    yaml_path = Path(__file__).resolve().parent.parent / "prompts" / "bug_to_user_story_v2.yml"
    prompts = load_prompts(str(yaml_path))
    assert isinstance(prompts, dict), "O YAML deve conter um mapeamento na raiz"
    assert "bug_to_user_story_v2" in prompts, "A chave raiz do prompt v2 não foi encontrada"
    return prompts["bug_to_user_story_v2"]


class TestPrompts:
    def test_prompt_has_system_prompt(self, prompt_data):
        """Verifica se o campo 'system_prompt' existe e não está vazio."""
        assert "system_prompt" in prompt_data, "O campo system_prompt não existe"
        assert isinstance(prompt_data["system_prompt"], str), (
            "system_prompt deve ser uma string"
        )
        assert prompt_data["system_prompt"].strip(), "system_prompt não pode estar vazio"

    def test_prompt_has_role_definition(self, prompt_data):
        """Verifica se o prompt define uma persona (ex: "Você é um Product Manager")."""
        system_prompt = prompt_data.get("system_prompt", "")
        assert re.search(r"você\s+é\s+especialista", system_prompt, re.IGNORECASE), (
            "system_prompt deve definir explicitamente a LLM como especialista"
        )

    def test_prompt_mentions_format(self, prompt_data):
        """Verifica se o prompt exige formato Markdown ou User Story padrão."""
        system_prompt = prompt_data.get("system_prompt", "")
        assert re.search(
            r"como\s+\[persona\],\s*eu\s+quero\s+\[objetivo\],\s*para\s+que\s+\[benefício\]",
            system_prompt,
            re.IGNORECASE,
        ), "O formato padrão de User Story não foi encontrado"
        for keyword in ("dado", "quando", "então", "critérios de aceitação"):
            assert keyword in system_prompt.lower(), (
                f"A instrução BDD deve conter o termo: {keyword}"
            )

    def test_prompt_has_few_shot_examples(self, prompt_data):
        """Verifica se o prompt contém exemplos de entrada/saída (técnica Few-shot)."""
        system_prompt = prompt_data.get("system_prompt", "")
        example_headers = list(
            re.finditer(r"^\s*Exemplo\b[^\n]*", system_prompt, re.IGNORECASE | re.MULTILINE)
        )
        verification = re.search(
            r"^\s*Antes de (?:responder|apresentar)\b",
            system_prompt,
            re.IGNORECASE | re.MULTILINE,
        )

        assert len(example_headers) >= 3, "O prompt deve conter pelo menos três exemplos"

        example_blocks = []
        for index, header in enumerate(example_headers):
            block_end = len(system_prompt)
            if index + 1 < len(example_headers):
                block_end = example_headers[index + 1].start()
            if verification and verification.start() > header.start():
                block_end = min(block_end, verification.start())
            example_blocks.append(system_prompt[header.start():block_end])

        for index, block in enumerate(example_blocks, start=1):
            input_marker = re.search(r"^\s*Input\s*:", block, re.IGNORECASE | re.MULTILINE)
            output_marker = re.search(r"^\s*Output\s*:", block, re.IGNORECASE | re.MULTILINE)
            assert input_marker, f"Exemplo {index} não possui delimitador Input"
            assert output_marker, f"Exemplo {index} não possui delimitador Output"
            assert input_marker.start() < output_marker.start(), (
                f"Exemplo {index} deve apresentar Input antes de Output"
            )

            example_input = block[input_marker.end():output_marker.start()].strip()
            example_output = block[output_marker.end():].strip()
            assert example_input, f"Input do exemplo {index} está vazio"
            assert example_output, f"Output do exemplo {index} está vazio"
            assert re.search(r"\bUser Story\b", example_output, re.IGNORECASE), (
                f"Output do exemplo {index} deve conter uma User Story"
            )
            assert re.search(r"\bCritérios de aceitação\b", example_output, re.IGNORECASE), (
                f"Output do exemplo {index} deve conter critérios de aceitação"
            )

            substantive_output = re.sub(
                r"\bUser Story\b|\bCritérios de aceitação\b",
                "",
                example_output,
                flags=re.IGNORECASE,
            ).strip()
            assert re.search(
                r"\bComo\b.+\bquero\b.+\bpara que\b",
                substantive_output,
                re.IGNORECASE | re.DOTALL,
            ), f"Output do exemplo {index} não contém uma User Story completa"
            assert all(
                re.search(rf"\b{term}\b", substantive_output, re.IGNORECASE)
                for term in ("Dado", "Quando", "Então")
            ), f"Output do exemplo {index} não contém critérios BDD completos"

    def test_prompt_no_todos(self, prompt_data):
        """Garante que você não esqueceu nenhum `[TODO]` no texto."""
        def text_values(value):
            if isinstance(value, dict):
                for item in value.values():
                    yield from text_values(item)
            elif isinstance(value, list):
                for item in value:
                    yield from text_values(item)
            elif isinstance(value, str):
                yield value

        text = "\n".join(text_values(prompt_data)).lower()
        assert "[todo]" not in text, "O prompt ainda contém o marcador [TODO]"

    def test_minimum_techniques(self, prompt_data):
        """Verifica (através dos metadados do yaml) se pelo menos 2 técnicas foram listadas."""
        is_valid, errors = validate_prompt_structure(prompt_data)
        assert is_valid, f"Falha na validação estrutural: {errors}"

        techniques = prompt_data.get("techniques_applied")
        assert isinstance(techniques, list), "techniques_applied deve ser uma lista"
        assert len(techniques) >= 2, "O prompt deve declarar pelo menos duas técnicas"

        expected_names = {
            "Role Prompting",
            "Few-Shot Prompting",
            "Structured Output",
            "Constraint-based Prompting",
            "Self-Verification",
        }
        names = []
        for index, technique in enumerate(techniques):
            assert isinstance(technique, dict), (
                f"A técnica {index + 1} deve ser um objeto"
            )
            name = technique.get("name")
            purpose = technique.get("purpose")
            assert isinstance(name, str) and name.strip(), (
                f"A técnica {index + 1} deve ter nome não vazio"
            )
            assert isinstance(purpose, str) and purpose.strip(), (
                f"A técnica {index + 1} deve ter propósito não vazio"
            )
            names.append(name.strip())

        normalized_names = [name.casefold() for name in names]
        assert len(normalized_names) == len(set(normalized_names)), (
            "techniques_applied não pode conter técnicas duplicadas"
        )
        assert expected_names.issubset(set(names)), (
            f"As cinco técnicas esperadas devem estar presentes: {sorted(expected_names)}"
        )

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

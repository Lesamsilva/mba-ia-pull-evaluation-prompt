"""
Script para fazer push de prompts otimizados ao LangSmith Prompt Hub.

Este script:
1. Lê os prompts otimizados de prompts/bug_to_user_story_v2.yml
2. Valida os prompts
3. Faz push PÚBLICO para o LangSmith Hub
4. Adiciona metadados (tags, descrição, técnicas utilizadas)

DICAS DE IMPLEMENTAÇÃO:

- O push é feito pelo cliente do LangSmith:

      from langsmith import Client
      from langchain_core.prompts import ChatPromptTemplate

      client = Client()
      prompt = ChatPromptTemplate.from_messages([
          ("system", system_prompt),
          ("user", user_prompt),
      ])
      url = client.push_prompt(
          f"{username}/bug_to_user_story_v2",
          object=prompt,
          is_public=True,
          description="...",
          tags=[...],
      )

- `username` vem de USERNAME_LANGSMITH_HUB no .env e precisa ser o seu handle
  do Hub. Se você ainda não tem um handle, veja as instruções no .env.example.

- A variável do template precisa ser {bug_report}, que é a chave de entrada
  usada no dataset de avaliação.

- Use `load_yaml` de utils.py para ler o arquivo .yml.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client
from langchain_core.prompts import ChatPromptTemplate
from utils import (
    check_env_vars,
    load_yaml,
    print_section_header,
    validate_prompt_structure,
)

load_dotenv()


def push_prompt_to_langsmith(prompt_name: str, prompt_data: dict) -> bool:
    """
    Faz push do prompt otimizado para o LangSmith Hub (PÚBLICO).

    Args:
        prompt_name: Nome do prompt
        prompt_data: Dados do prompt

    Returns:
        True se sucesso, False caso contrário
    """
    try:
        prompt = ChatPromptTemplate.from_messages([
            ("system", prompt_data["system_prompt"]),
            ("human", prompt_data["user_prompt"]),
        ])
        techniques = prompt_data["techniques_applied"]
        tags = [
            str(prompt_data["version"]).strip().lower(),
            *[
                "-".join(str(item["name"]).strip().lower().split())
                for item in techniques
            ],
        ]

        client = Client(api_key=os.environ["LANGSMITH_API_KEY"])
        url = client.push_prompt(
            prompt_name,
            object=prompt,
            is_public=True,
            description=prompt_data["description"],
            tags=tags,
            commit_description=f"Publicação do prompt otimizado {prompt_data['version']}.",
        )
        print(f"✅ Prompt publicado: {url}")
        return True
    except Exception as exc:
        print("❌ Falha ao publicar o prompt no LangSmith.")
        print(f"Tipo do erro: {type(exc).__name__}")
        return False


def validate_prompt(prompt_data: dict) -> tuple[bool, list]:
    """
    Valida estrutura básica de um prompt (versão simplificada).

    Args:
        prompt_data: Dados do prompt

    Returns:
        (is_valid, errors) - Tupla com status e lista de erros
    """
    errors = []

    if not isinstance(prompt_data, dict):
        return False, ["prompt_data deve ser um dicionário"]

    structure_valid = False
    try:
        structure_valid, structure_errors = validate_prompt_structure(prompt_data)
        errors.extend(structure_errors)
    except Exception as exc:
        errors.append(f"Estrutura básica inválida: {type(exc).__name__}")

    if not isinstance(prompt_data.get("description"), str) or not prompt_data.get(
        "description", ""
    ).strip():
        errors.append("description deve ser uma string não vazia")

    if prompt_data.get("version") != "v2":
        errors.append("version deve ser v2")

    techniques = prompt_data.get("techniques_applied")
    if not isinstance(techniques, list):
        errors.append("techniques_applied deve ser uma lista")
    else:
        if len(techniques) != 5:
            errors.append("techniques_applied deve conter exatamente 5 técnicas")
        for index, technique in enumerate(techniques):
            if not isinstance(technique, dict):
                errors.append(f"techniques_applied[{index}] deve ser um objeto")
                continue
            for field in ("name", "purpose"):
                value = technique.get(field)
                if not isinstance(value, str) or not value.strip():
                    errors.append(
                        f"techniques_applied[{index}].{field} deve ser uma string não vazia"
                    )

    for field in ("system_prompt", "user_prompt"):
        value = prompt_data.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{field} deve ser uma string não vazia")

    if not errors:
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", prompt_data["system_prompt"]),
                ("human", prompt_data["user_prompt"]),
            ])
            if prompt.input_variables != ["bug_report"]:
                errors.append(
                    "ChatPromptTemplate deve ter apenas a variável de entrada bug_report"
                )
        except Exception as exc:
            errors.append(f"Não foi possível construir o ChatPromptTemplate: {type(exc).__name__}")

    return not errors and structure_valid, errors


def main():
    """Função principal"""
    print_section_header("Push público do prompt otimizado v2 no LangSmith")

    if not check_env_vars(["LANGSMITH_API_KEY", "USERNAME_LANGSMITH_HUB"]):
        return 1

    prompt_path = (
        Path(__file__).resolve().parent.parent
        / "prompts"
        / "bug_to_user_story_v2.yml"
    )
    yaml_data = load_yaml(str(prompt_path))
    if not isinstance(yaml_data, dict):
        print("❌ Não foi possível carregar uma estrutura YAML válida.")
        return 1

    prompt_data = yaml_data.get("bug_to_user_story_v2")
    if not isinstance(prompt_data, dict):
        print("❌ A chave raiz bug_to_user_story_v2 não foi encontrada.")
        return 1

    is_valid, errors = validate_prompt(prompt_data)
    if not is_valid:
        print("❌ O prompt v2 falhou na validação:")
        for error in errors:
            print(f"   - {error}")
        return 1

    prompt_name = f"{os.environ['USERNAME_LANGSMITH_HUB']}/bug_to_user_story_v2"
    return 0 if push_prompt_to_langsmith(prompt_name, prompt_data) else 1


if __name__ == "__main__":
    sys.exit(main())

"""
Script para fazer pull de prompts do LangSmith Prompt Hub.

Este script:
1. Conecta ao LangSmith usando credenciais do .env
2. Faz pull do prompt semente do desafio
3. Salva localmente em prompts/bug_to_user_story_v1.yml

DICAS DE IMPLEMENTAÇÃO:

- O pull é feito pelo cliente do LangSmith:

      from langsmith import Client
      client = Client()
      prompt = client.pull_prompt(
          "leonanluppi/bug_to_user_story_v1",
          dangerously_pull_public_prompt=True,
      )

- O parâmetro `dangerously_pull_public_prompt=True` é obrigatório sempre que o
  identificador tem dono explícito ("owner/nome"). O LangSmith bloqueia esse pull
  por padrão porque um prompt do Hub é um objeto LangChain serializado, que pode
  vir de terceiros. Aqui o prompt é o do desafio, então o risco é conhecido.

- O retorno é um ChatPromptTemplate. Para extrair o conteúdo das mensagens,
  use a serialização nativa do LangChain (`prompt.messages`, e o atributo
  `.prompt.template` de cada mensagem).

- Use `save_yaml` de utils.py para gravar o resultado no arquivo .yml.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from langsmith import Client
from langchain_core.prompts.chat import (
    HumanMessagePromptTemplate,
    SystemMessagePromptTemplate,
)
from utils import save_yaml, check_env_vars, print_section_header

load_dotenv()


def _extract_prompt_messages(prompt):
    """Extrai integralmente os templates system e human do prompt."""
    system_parts = []
    user_parts = []

    for message in prompt.messages:
        message_prompt = getattr(message, "prompt", None)
        template = getattr(message_prompt, "template", None)
        if template is None:
            continue

        if isinstance(message, SystemMessagePromptTemplate):
            system_parts.append(template)
        elif isinstance(message, HumanMessagePromptTemplate):
            user_parts.append(template)

    if not system_parts or not user_parts:
        return None

    return {
        "system_prompt": "\n\n".join(system_parts),
        "user_prompt": "\n\n".join(user_parts),
    }


def pull_prompts_from_langsmith():
    """Recupera o prompt público e salva sua representação em YAML."""
    if not check_env_vars(["LANGSMITH_API_KEY"]):
        return False

    prompt_name = "leonanluppi/bug_to_user_story_v1"
    output_path = Path(__file__).resolve().parent.parent / "prompts" / "bug_to_user_story_v1.yml"

    try:
        client = Client(api_key=os.environ["LANGSMITH_API_KEY"])
        prompt = client.pull_prompt(
            prompt_name,
            dangerously_pull_public_prompt=True,
        )
    except Exception as exc:
        print("❌ Falha ao recuperar o prompt do LangSmith.")
        print(f"Tipo do erro: {type(exc).__name__}")
        return False

    message_data = _extract_prompt_messages(prompt)
    if message_data is None:
        print("❌ O prompt recuperado não contém mensagens system e human obrigatórias.")
        return False

    prompt_data = {
        "bug_to_user_story_v1": {
            "description": "Prompt para converter relatos de bugs em User Stories",
            "system_prompt": message_data["system_prompt"],
            "user_prompt": message_data["user_prompt"],
            "version": "v1",
        }
    }

    if not save_yaml(prompt_data, str(output_path)):
        print("❌ Não foi possível persistir o prompt recuperado.")
        return False

    print(f"✅ Prompt salvo em: {output_path}")
    return True


def main():
    """Função principal"""
    print_section_header("Pull do prompt público do LangSmith")
    return 0 if pull_prompts_from_langsmith() else 1


if __name__ == "__main__":
    sys.exit(main())

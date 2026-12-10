import os
import django

# Configure o módulo de configurações do seu projeto Django
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE", "erp.settings"
)  # Altere 'erp.settings' para o nome do seu projeto se necessário
django.setup()

from modules.escola.models import RegistroReplanejamento


def inspecionar_banco():
    total_geral = RegistroReplanejamento.objects.count()
    print(f"\n========================================")
    print(f" TOTAL DE REGISTROS NO BANCO: {total_geral}")
    print(f"========================================\n")

    if total_geral == 0:
        print(
            "O banco de dados está vazio. Execute os uploads via API ou Swagger (/docs)."
        )
        return

    # Agrupamento por Escola e Tipo de Documento
    from django.db.models import Count

    resumo = RegistroReplanejamento.objects.values("escola", "tipo_documento").annotate(
        total=Count("id")
    )

    print("--- Distribuição por Escola e Tipo ---")
    for item in resumo:
        print(
            f"Escola: {item['escola']} | Tipo: {item['tipo_documento']} | Registros: {item['total']}"
        )

    print("\n--- Amostra dos 5 Primeiros Alunos ---")
    amostra = RegistroReplanejamento.objects.all()[:5]
    for r in amostra:
        print(
            f"Aluno: {r.nome_aluno} | Disciplina: {r.disciplina} | Média: {r.media_final} | Escola: {r.escola}"
        )


if __name__ == "__main__":
    inspecionar_banco()

from typing import Any, Dict, List
import pandas as pd


def converter_nota_para_float(valor: Any) -> float:
    """Converte valores com segurança para float, tratando 'S/N', '-', etc."""
    if pd.isna(valor) or valor is None:
        return 0.0

    if isinstance(valor, (int, float)):
        return float(valor)

    val_str = str(valor).strip().replace(",", ".")

    if val_str.upper() in ["S/N", "SN", "-", "ND", "N/A", ""]:
        return 0.0

    try:
        return float(val_str)
    except ValueError:
        return 0.0


def processar_planilha_replanejamento(
    file_path_or_bytes,
) -> List[Dict[str, Any]]:
    """Processa planilhas de disciplinas, consolidados AVA/TarefaSP e Mapões de conselho."""
    xls = pd.ExcelFile(file_path_or_bytes)
    registros_consolidados = []

    for sheet_name in xls.sheet_names:
        df = pd.read_excel(xls, sheet_name=sheet_name)
        cols_upper = {str(c).strip().upper(): c for c in df.columns}

        # 1. Disciplinas Técnicas / Consolidado AVA & TarefaSP
        if "NOME" in cols_upper and (
            "MÉDIA" in cols_upper
            or "MEDIA" in cols_upper
            or "MEDIA_FINAL" in cols_upper
        ):
            col_nome = cols_upper["NOME"]
            col_media = (
                cols_upper.get("MÉDIA")
                or cols_upper.get("MEDIA")
                or cols_upper.get("MEDIA_FINAL")
            )
            col_num = (
                cols_upper.get("N°") or cols_upper.get("Nº") or cols_upper.get("NUMERO")
            )
            col_sit = cols_upper.get("SITUAÇÃO") or cols_upper.get("SITUACAO")
            col_ava = cols_upper.get("AVA") or cols_upper.get("NOTA_AVA")
            col_tarefa = (
                cols_upper.get("TAREFASP")
                or cols_upper.get("TAREFA_SP")
                or cols_upper.get("NOTA_TAREFASP")
            )
            col_rasc = cols_upper.get("RASCUNHOS") or cols_upper.get(
                "RASCUNHOS_TAREFASP"
            )

            for _, row in df.iterrows():
                nome = row.get(col_nome)
                if pd.isna(nome) or str(nome).strip() == "":
                    continue

                nota_ava = (
                    converter_nota_para_float(row.get(col_ava)) if col_ava else 0.0
                )
                nota_tarefa = (
                    converter_nota_para_float(row.get(col_tarefa))
                    if col_tarefa
                    else 0.0
                )
                media_planilha = converter_nota_para_float(row.get(col_media))

                # Se a planilha trouxer AVA e TarefaSP sem média preenchida, aplica peso 50%/50%
                if media_planilha == 0.0 and (nota_ava > 0 or nota_tarefa > 0):
                    media_planilha = round((nota_ava * 0.5) + (nota_tarefa * 0.5), 2)

                num_val = row.get(col_num) if col_num else None
                numero = (
                    int(num_val)
                    if pd.notna(num_val) and str(num_val).strip().isdigit()
                    else None
                )

                rasc_val = row.get(col_rasc) if col_rasc else 0
                rascunhos = int(converter_nota_para_float(rasc_val))

                registros_consolidados.append(
                    {
                        "tipo_documento": (
                            "AVA_TAREFASP"
                            if (col_ava or col_tarefa)
                            else "DISCIPLINA_TECNICA"
                        ),
                        "aba_disciplina": sheet_name.strip(),
                        "numero": numero,
                        "situacao": (
                            str(row.get(col_sit, "Ativo")).strip()
                            if col_sit and pd.notna(row.get(col_sit))
                            else "Ativo"
                        ),
                        "nome_aluno": str(nome).strip(),
                        "trabalho": converter_nota_para_float(row.get("Trabalho")),
                        "atividades": converter_nota_para_float(row.get("Atividades")),
                        "prova": converter_nota_para_float(row.get("Prova")),
                        "prova_paulista": converter_nota_para_float(
                            row.get("Prova Paulista")
                        ),
                        "nota_ava": nota_ava,
                        "nota_tarefasp": nota_tarefa,
                        "rascunhos_tarefasp": rascunhos,
                        "media_final": media_planilha,
                    }
                )

        # 2. Mapão de Conselho (FGB)
        elif "ALUNO" in cols_upper:
            col_aluno = cols_upper["ALUNO"]
            df_alunos = df.dropna(subset=[col_aluno])

            for _, row in df_alunos.iterrows():
                aluno_nome = row.get(col_aluno)
                if pd.isna(aluno_nome) or str(aluno_nome).strip() == "":
                    continue

                registros_consolidados.append(
                    {
                        "tipo_documento": "MAPAO_CONSELHO",
                        "bimestre": sheet_name.strip(),
                        "nome_aluno": str(aluno_nome).strip(),
                        "situacao": (
                            str(row.get("SITUAÇÃO", "Ativo")).strip()
                            if pd.notna(row.get("SITUAÇÃO"))
                            else "Ativo"
                        ),
                        "faltas_totais": converter_nota_para_float(row.get("TF")),
                        "frequencia_pct": (
                            str(row.get("Fre(%)", "100%")).strip()
                            if pd.notna(row.get("Fre(%)"))
                            else "100%"
                        ),
                    }
                )

    return registros_consolidados

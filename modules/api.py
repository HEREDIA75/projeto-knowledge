from datetime import date
import io
from typing import Dict, List, Optional
from django.db.models import Avg, Sum
from django.shortcuts import get_object_or_404
from ninja import File, NinjaAPI, Router, Schema
from ninja.errors import HttpError
from ninja.files import UploadedFile

# --- Autenticação Padronizada ---
from core.authentication import FirebaseHttpBearer
from core.firebase import db

# --- Models e Schemas do Módulo Principal ---
from .models import (
    Challenge,
    Course,
    RegistroReplanejamento,
    RelatorioAEELibras,
    TrechoExpedicao,
    UserProgress,
)
from .schemas import CourseSchema, ProgressResponseSchema, SubmitChallengeSchema

# --- Routers de Outros Módulos (ERP) ---
from modules.financeiro.views import router as financeiro_router

# --- Parser ETL para Tratamento de Planilhas ---
from modules.escola.parser import processar_planilha_replanejamento

firebase_auth = FirebaseHttpBearer()

# --- Instância Principal da API ---
api = NinjaAPI(
    title="ERP & Knowledge Platform API",
    version="1.2.0",
    description="API unificada para Gestão Empresarial, Plataforma Educacional, EduMetrics Pro (AEE/Libras) e Expedição Ártico 2027",
    docs_url="/docs",
)

# --- Routers Internos ---
user_router = Router(tags=["Usuário"])
games_router = Router(tags=["Jogos Interativos"])
produtos_router = Router(tags=["Produtos & Catálogo"])
escola_router = Router(tags=["Replanejamento Escolar & ETL"])
aee_router = Router(tags=["Educação Especial, AEE & Libras"])
artico_router = Router(tags=["Expedição Ártico 2027 & Portfólio"])


# --- Schemas de Usuários, Jogos e Produtos ---
class UserProfileSchema(Schema):
    uid: str
    email: Optional[str] = None
    name: str


class HealthCheckSchema(Schema):
    status: str
    firebase_connected: bool


class GameSchema(Schema):
    id: str
    titulo: str
    slug: str
    descricao: str
    categoria: str
    icone: str


class GameSubmitPayloadSchema(Schema):
    score: int
    tempo_segundos: Optional[int] = 0
    metadados: Optional[dict] = None


class GameSubmitResponseSchema(Schema):
    sucesso: bool
    pontos_ganhos: int
    mensagem: str


class ProdutoSchema(Schema):
    id: int
    nome: str
    preco: float
    estoque: int


# --- Schemas do Replanejamento Escolar ---
class UploadResponseSchema(Schema):
    sucesso: bool
    arquivo: str
    escola: str
    turma: str
    total_registros: int
    mensagem: str


class DuplaTutoriaSchema(Schema):
    disciplina: str
    monitor: str
    nota_monitor: float
    aluno_recomposicao: str
    nota_recomposicao: float


class ReplanejamentoDashboardSchema(Schema):
    escola: str
    turma: str
    total_alunos: int
    media_geral: float
    alunos_recomposicao_count: int
    total_rascunhos_tarefasp: int
    duplas_tutoria: List[DuplaTutoriaSchema]


class BoletimItemSchema(Schema):
    disciplina: str
    trabalho: float
    atividades: float
    prova: float
    prova_paulista: float
    nota_ava: float
    nota_tarefasp: float
    rascunhos_tarefasp: int
    media_final: float


class AlunoDetalheSchema(Schema):
    nome: str
    escola: str
    turma: str
    media_geral: float
    situacao_pedagogica: str
    intervencao_sugerida: str
    boletim: List[BoletimItemSchema]


# --- Schemas AEE / Libras ---
class RelatorioAEEInSchema(Schema):
    escola: str = "E.E. Prof. Walkir Vergani"
    nome_estudante: str
    turma_serie: str
    data_observacao: date
    docente_responsavel: str = "Prof. Wanderson Tadeu Heredia"
    modalidade_atendimento: str = "AEE / Intérprete de Libras"
    comunicacao_libras: str = ""
    adaptacoes_curriculares: str = ""
    interacao_autonomia: str = ""
    encaminhamentos: str = ""


class RelatorioAEEOutSchema(RelatorioAEEInSchema):
    id: int


# --- Schemas Expedição Ártico 2027 ---
class TrechoExpedicaoOutSchema(Schema):
    id: int
    ordem: int
    data_inicio: str
    data_fim: str
    origem: str
    destino: str
    pais: str
    modal_transporte: str
    hospedagem_nome: str
    hospedagem_status: str
    custo_estimado_eur: float
    link_mapa: str
    notas_pedagogicas: str


# --- Base de Dados Estática / Mapeamento de Jogos ---
JOGOS_DISPONIVEIS = [
    {
        "id": "battleship",
        "titulo": "Batalha Naval Algorítmica",
        "slug": "batalha-naval",
        "descricao": "Jogo de coordenadas e matrizes para treinar lógica de programação.",
        "categoria": "Algoritmos",
        "icone": "ship",
    },
    {
        "id": "hangman",
        "titulo": "Jogo da Forca Python",
        "slug": "jogo-da-forca",
        "descricao": "Adivinhe as palavras-chave e sintaxes da linguagem Python.",
        "categoria": "Python",
        "icone": "code",
    },
    {
        "id": "kanban",
        "titulo": "Simulador de Quadro Kanban",
        "slug": "kanban-sim",
        "descricao": "Desafio interativo de fluxo de trabalho e metodologias ágeis.",
        "categoria": "Agile",
        "icone": "kanban",
    },
]


# --- Rotas Globais / Públicas ---
@api.get("/healthcheck", response=HealthCheckSchema, tags=["Sistema"])
def healthcheck(request):
    """Verifica a integridade do sistema e conexão com o Firebase DB."""
    return {"status": "online", "firebase_connected": db is not None}


@api.get("/courses", response=List[CourseSchema], tags=["Cursos"])
def list_courses(request):
    """Lista todos os cursos ativos na plataforma."""
    return Course.objects.filter(is_active=True)


# --- Rotas do Router: Usuário ---
@user_router.get("/profile", response=UserProfileSchema, auth=firebase_auth)
def get_user_profile(request):
    """Retorna o perfil do usuário autenticado via Firebase."""
    user = request.auth
    return {
        "uid": getattr(user, "username", str(user)),
        "email": getattr(user, "email", None),
        "name": getattr(user, "first_name", None)
        or getattr(user, "username", "Usuário"),
    }


@user_router.post(
    "/challenges/submit",
    response=ProgressResponseSchema,
    auth=firebase_auth,
)
def submit_challenge(request, payload: SubmitChallengeSchema):
    """Valida o código submetido em um desafio e atualiza o progresso."""
    user = request.auth
    challenge = get_object_or_404(Challenge, id=payload.challenge_id)

    is_correct = payload.submitted_code.strip() == challenge.expected_output.strip()

    progress, _ = UserProgress.objects.update_or_create(
        firebase_uid=getattr(user, "username", str(user)),
        challenge=challenge,
        defaults={"submitted_code": payload.submitted_code, "completed": is_correct},
    )
    return progress


# --- Rotas do Router: Jogos ---
@games_router.get("", response=List[GameSchema])
def listar_jogos(request):
    """Retorna a lista de jogos interativos disponíveis no portal."""
    return JOGOS_DISPONIVEIS


@games_router.get("/{slug}", response=GameSchema)
def obter_jogo(request, slug: str):
    """Retorna os detalhes de um jogo específico pelo slug ou id."""
    for jogo in JOGOS_DISPONIVEIS:
        if jogo["slug"] == slug or jogo["id"] == slug:
            return jogo
    raise HttpError(404, "Jogo não encontrado.")


@games_router.post(
    "/{slug}/submit", response=GameSubmitResponseSchema, auth=firebase_auth
)
def registrar_pontuacao_jogo(request, slug: str, payload: GameSubmitPayloadSchema):
    """Registra o progresso e a pontuação obtida pelo usuário ao finalizar uma partida."""
    user = request.auth
    pontos_calculados = payload.score * 10
    identificador = getattr(user, "email", None) or getattr(user, "username", "Usuário")

    return {
        "sucesso": True,
        "pontos_ganhos": pontos_calculados,
        "mensagem": f"Partida registrada com sucesso para o usuário {identificador}!",
    }


# --- Rotas do Router: Produtos ---
@produtos_router.get("", response=List[ProdutoSchema])
def listar_produtos(request):
    """Retorna o catálogo de produtos para sincronização do PDV/Frontend."""
    return [
        {"id": 1, "nome": "Teclado Mecânico RGB", "preco": 250.00, "estoque": 15},
        {"id": 2, "nome": "Mouse Gamer 16000 DPI", "preco": 120.00, "estoque": 30},
        {"id": 3, "nome": "Monitor 24' Full HD 144Hz", "preco": 899.90, "estoque": 8},
    ]


# --- ROUTER: Replanejamento Escolar & Parsing de Planilhas ---
def _detectar_turma_arquivo(filename: str) -> str:
    if "6082" in filename or "2" in filename:
        return "2ª Série C - Turma 6082 (Desenv. de Sistemas)"
    if "3" in filename:
        return "3ª Série C (Desenv. de Sistemas)"
    return "2ª Série C - Turma 6082 (Desenv. de Sistemas)"


@escola_router.post("/upload-disciplinas/", response=UploadResponseSchema)
def upload_planilha_disciplinas(request, file: UploadedFile = File(...)):
    """Processa planilhas de disciplinas (.xlsx) e grava os registros no PostgreSQL."""
    if not file.name.endswith(".xlsx"):
        raise HttpError(400, "Formato inválido. Envie um arquivo Excel (.xlsx).")

    file_bytes = io.BytesIO(file.read())
    registros = processar_planilha_replanejamento(file_bytes)

    escola_identificada = (
        "EE Prof. Walkir Vergani"
        if "Walkir" in file.name or "6082" in file.name
        else "EE Profª Maria José da Penha Frúgoli"
    )
    turma_identificada = _detectar_turma_arquivo(file.name)

    objetos_para_salvar = [
        RegistroReplanejamento(
            escola=escola_identificada,
            turma=turma_identificada,
            tipo_documento=item.get("tipo_documento", "DISCIPLINA_TECNICA"),
            disciplina=item.get("aba_disciplina", "Geral"),
            numero=item.get("numero"),
            situacao=item.get("situacao", "Ativo"),
            nome_aluno=item.get("nome_aluno"),
            trabalho=item.get("trabalho", 0.0),
            atividades=item.get("atividades", 0.0),
            prova=item.get("prova", 0.0),
            prova_paulista=item.get("prova_paulista", 0.0),
            nota_ava=item.get("nota_ava", 0.0),
            nota_tarefasp=item.get("nota_tarefasp", 0.0),
            rascunhos_tarefasp=item.get("rascunhos_tarefasp", 0),
            media_final=item.get("media_final", 0.0),
        )
        for item in registros
    ]
    RegistroReplanejamento.objects.bulk_create(objetos_para_salvar)

    return {
        "sucesso": True,
        "arquivo": file.name,
        "escola": escola_identificada,
        "turma": turma_identificada,
        "total_registros": len(objetos_para_salvar),
        "mensagem": f"Planilha processada! {len(objetos_para_salvar)} registros gravados ({turma_identificada}).",
    }


@escola_router.post("/upload-mapao/", response=UploadResponseSchema)
def upload_mapao_fgb(request, file: UploadedFile = File(...)):
    """Processa Mapões do Conselho de Classe (.xlsx) e grava no PostgreSQL."""
    if not file.name.endswith(".xlsx"):
        raise HttpError(400, "Formato inválido. Envie o Mapão em arquivo .xlsx.")

    file_bytes = io.BytesIO(file.read())
    registros = processar_planilha_replanejamento(file_bytes)

    escola_identificada = (
        "EE Prof. Walkir Vergani"
        if "Walkir" in file.name or "4BI" in file.name.upper()
        else "EE Profª Maria José da Penha Frúgoli"
    )
    turma_identificada = _detectar_turma_arquivo(file.name)

    objetos_para_salvar = [
        RegistroReplanejamento(
            escola=escola_identificada,
            turma=turma_identificada,
            tipo_documento=item.get("tipo_documento", "MAPAO_CONSELHO"),
            bimestre=item.get("bimestre", "4º Bimestre"),
            disciplina="Mapão Geral (FGB)",
            situacao=item.get("situacao", "Ativo"),
            nome_aluno=item.get("nome_aluno"),
            faltas_totais=item.get("faltas_totais", 0.0),
            frequencia_pct=item.get("frequencia_pct", "100%"),
        )
        for item in registros
    ]
    RegistroReplanejamento.objects.bulk_create(objetos_para_salvar)

    return {
        "sucesso": True,
        "arquivo": file.name,
        "escola": escola_identificada,
        "turma": turma_identificada,
        "total_registros": len(objetos_para_salvar),
        "mensagem": f"Mapão importado! {len(objetos_para_salvar)} registros gravados no banco.",
    }


@escola_router.get("/dashboard/{escola_slug}", response=ReplanejamentoDashboardSchema)
def obter_dados_dashboard(request, escola_slug: str, turma: Optional[str] = None):
    """Retorna os indicadores reais do banco PostgreSQL e gera duplas de tutoria automaticamente."""
    filtro_escola = "Walkir" if "walkir" in escola_slug.lower() else "Frúgoli"
    nome_escola = (
        "EE Prof. Walkir Vergani"
        if filtro_escola == "Walkir"
        else "EE Profª Maria José da Penha Frúgoli"
    )

    qs = RegistroReplanejamento.objects.filter(escola__icontains=filtro_escola)
    if turma:
        qs = qs.filter(turma__icontains=turma)

    if not qs.exists():
        return {
            "escola": nome_escola,
            "turma": turma or "2ª Série C - Turma 6082 (Desenv. de Sistemas)",
            "total_alunos": 0,
            "media_geral": 0.0,
            "alunos_recomposicao_count": 0,
            "total_rascunhos_tarefasp": 0,
            "duplas_tutoria": [],
        }

    alunos_unicos = qs.values_list("nome_aluno", flat=True).distinct().count()
    notas_validas = qs.filter(media_final__gt=0)
    media_geral = round(notas_validas.aggregate(m=Avg("media_final"))["m"] or 0.0, 2)
    alunos_recomposicao = (
        notas_validas.filter(media_final__lt=5.0)
        .values_list("nome_aluno", flat=True)
        .distinct()
        .count()
    )
    total_rascunhos = qs.aggregate(r=Sum("rascunhos_tarefasp"))["r"] or 0

    duplas = []
    disciplinas = notas_validas.values_list("disciplina", flat=True).distinct()
    for disc in disciplinas:
        monitores = list(
            notas_validas.filter(disciplina=disc, media_final__gte=8.5).order_by(
                "-media_final"
            )[:3]
        )
        recomp = list(
            notas_validas.filter(disciplina=disc, media_final__lt=5.0).order_by(
                "media_final"
            )[:3]
        )
        for mon, rec in zip(monitores, recomp):
            duplas.append(
                {
                    "disciplina": disc,
                    "monitor": mon.nome_aluno,
                    "nota_monitor": mon.media_final,
                    "aluno_recomposicao": rec.nome_aluno,
                    "nota_recomposicao": rec.media_final,
                }
            )

    return {
        "escola": nome_escola,
        "turma": turma or qs.first().turma,
        "total_alunos": alunos_unicos,
        "media_geral": media_geral,
        "alunos_recomposicao_count": alunos_recomposicao,
        "total_rascunhos_tarefasp": total_rascunhos,
        "duplas_tutoria": duplas[:10],
    }


@escola_router.get("/alunos/", response=List[Dict[str, str]])
def listar_alunos(request, escola: Optional[str] = None):
    """Retorna a lista de alunos únicos cadastrados no banco."""
    query = RegistroReplanejamento.objects.all()
    if escola:
        query = query.filter(escola__icontains=escola)

    alunos = (
        query.values("nome_aluno", "escola", "turma").distinct().order_by("nome_aluno")
    )
    return [
        {"nome": a["nome_aluno"], "escola": a["escola"], "turma": a["turma"]}
        for a in alunos
    ]


@escola_router.get("/aluno/{nome_aluno}/desempenho", response=AlunoDetalheSchema)
def obter_desempenho_aluno(request, nome_aluno: str):
    """Retorna o raio-x pedagógico completo do estudante."""
    registros = RegistroReplanejamento.objects.filter(nome_aluno__iexact=nome_aluno)
    if not registros.exists():
        raise HttpError(404, "Aluno não encontrado no banco de dados.")

    primeiro = registros.first()
    boletim = []
    soma_medias = 0.0
    qtd_notas = 0

    for r in registros:
        boletim.append(
            {
                "disciplina": r.disciplina,
                "trabalho": r.trabalho,
                "atividades": r.atividades,
                "prova": r.prova,
                "prova_paulista": r.prova_paulista,
                "nota_ava": r.nota_ava,
                "nota_tarefasp": r.nota_tarefasp,
                "rascunhos_tarefasp": r.rascunhos_tarefasp,
                "media_final": r.media_final,
            }
        )
        if r.media_final > 0:
            soma_medias += r.media_final
            qtd_notas += 1

    media_geral = round(soma_medias / qtd_notas, 2) if qtd_notas > 0 else 0.0

    if media_geral < 5.0:
        situacao = "Em Recomposição Contínua"
        intervencao = "Inclusão imediata em Dupla de Tutoria com aluno monitor e plano individual de recomposição."
    elif media_geral >= 8.5:
        situacao = "Excelência / Monitor Potencial"
        intervencao = "Convocação para atuar como Monitor de Tutoria e projetos avançados de extensão."
    else:
        situacao = "Regular / Acompanhamento"
        intervencao = (
            "Manutenção do acompanhamento nas atividades regulares de sala de aula."
        )

    return {
        "nome": nome_aluno,
        "escola": primeiro.escola,
        "turma": primeiro.turma,
        "media_geral": media_geral,
        "situacao_pedagogica": situacao,
        "intervencao_sugerida": intervencao,
        "boletim": boletim,
    }


# --- ROUTER: Educação Especial, AEE & Libras (Nuvem) ---
@aee_router.get("/relatorios", response=List[RelatorioAEEOutSchema])
def listar_relatorios_aee(request):
    return RelatorioAEELibras.objects.all()


@aee_router.post("/relatorios", response=RelatorioAEEOutSchema)
def criar_relatorio_aee(request, payload: RelatorioAEEInSchema):
    return RelatorioAEELibras.objects.create(**payload.dict())


@aee_router.delete("/relatorios/{relatorio_id}")
def excluir_relatorio_aee(request, relatorio_id: int):
    relatorio = get_object_or_404(RelatorioAEELibras, id=relatorio_id)
    relatorio.delete()
    return {"sucesso": True}


# --- ROUTER: Expedição Ártico 2027 & Portfólio ---
@artico_router.get("/trechos", response=List[TrechoExpedicaoOutSchema])
def listar_trechos_expedicao(request):
    """Lista os trechos da Expedição Ártico 2027 (popula os 12 trechos base se estiver vazio)."""
    if not TrechoExpedicao.objects.exists():
        trechos_base = [
            (
                1,
                "31/12/2026",
                "01/01/2027",
                "São Paulo (GRU)",
                "Milão (MXP)",
                "Itália",
                "Voo Internacional",
                "Hotel Malpensa / Decathlon",
                "Confirmado",
                0.0,
                "Fuso horário e compras técnicas de frio extremo",
            ),
            (
                2,
                "02/01/2027",
                "05/01/2027",
                "Milão",
                "Estocolmo",
                "Suécia",
                "Voo Regional",
                "Estocolmo Centro",
                "Confirmado",
                280.0,
                "Logística escandinava e conversão BRL -> SEK",
            ),
            (
                3,
                "05/01/2027",
                "08/01/2027",
                "Estocolmo",
                "Kiruna (Lapônia)",
                "Suécia",
                "Trem Noturno Artic Circle",
                "Cabine Dormitório / Kiruna",
                "Confirmado",
                340.0,
                "Cruzamento do Círculo Polar Ártico (66°33'N)",
            ),
            (
                4,
                "08/01/2027",
                "11/01/2027",
                "Kiruna",
                "Abisko National Park",
                "Suécia",
                "Trem Ártico",
                "Abisko Turiststation",
                "Confirmado",
                310.0,
                "Aurora Boreal, magnetosfera e física atmosférica",
            ),
            (
                5,
                "11/01/2027",
                "15/01/2027",
                "Abisko",
                "Narvik / Tromsø",
                "Noruega",
                "Trem Ofoten + Ônibus Ártico",
                "Tromsø Arctic Base",
                "Confirmado",
                420.0,
                "Corrente do Golfo e geopolítica do Mar da Noruega",
            ),
            (
                6,
                "15/01/2027",
                "18/01/2027",
                "Tromsø",
                "Alta / Cabo Norte",
                "Noruega",
                "Expedição Terrestre",
                "Base Finnmark",
                "Pendente",
                390.0,
                "Extremo norte continental europeu",
            ),
            (
                7,
                "18/01/2027",
                "21/01/2027",
                "Tromsø",
                "Oslo",
                "Noruega",
                "Voo Doméstico",
                "Oslo Sentrum",
                "Confirmado",
                260.0,
                "Economia nórdica e fundo soberano",
            ),
            (
                8,
                "21/01/2027",
                "25/01/2027",
                "Oslo",
                "Reykjavik",
                "Islândia",
                "Voo Atlântico Norte",
                "Reykjavik Base",
                "Confirmado",
                450.0,
                "Dorsal Mesoatlântica e energia geotérmica",
            ),
            (
                9,
                "25/01/2027",
                "28/01/2027",
                "Reykjavik",
                "Costa Sul & Geleiras (Vík)",
                "Islândia",
                "Expedição 4x4",
                "Vík í Mýrdal",
                "Confirmado",
                480.0,
                "Criologia, geleiras Vatnajökull e vulcanismo",
            ),
            (
                10,
                "28/01/2027",
                "29/01/2027",
                "Vík",
                "Círculo Dourado & Keflavik",
                "Islândia",
                "Transfer Terrestre",
                "Keflavik Airport",
                "Pendente",
                190.0,
                "Placas tectônicas Euroasiática e Norte-Americana",
            ),
            (
                11,
                "29/01/2027",
                "30/01/2027",
                "Keflavik (KEF)",
                "Milão (MXP)",
                "Itália",
                "Voo Retorno Europa",
                "Malpensa",
                "Confirmado",
                140.0,
                "Fechamento cambial EUR/ISK/NOK/SEK",
            ),
            (
                12,
                "30/01/2027",
                "31/01/2027",
                "Milão (MXP)",
                "São Paulo (GRU)",
                "Brasil",
                "Voo Internacional",
                "Retorno Brasil",
                "Confirmado",
                0.0,
                "Consolidação de dados para aulas e canal YouTube",
            ),
        ]
        TrechoExpedicao.objects.bulk_create(
            [
                TrechoExpedicao(
                    ordem=t[0],
                    data_inicio=t[1],
                    data_fim=t[2],
                    origem=t[3],
                    destino=t[4],
                    pais=t[5],
                    modal_transporte=t[6],
                    hospedagem_nome=t[7],
                    hospedagem_status=t[8],
                    custo_estimado_eur=t[9],
                    notas_pedagogicas=t[10],
                )
                for t in trechos_base
            ]
        )
    return TrechoExpedicao.objects.all()


# --- Registro de Todos os Routers na API Unificada ---
api.add_router("/user", user_router)
api.add_router("/jogos", games_router)
api.add_router("/financeiro", financeiro_router)
api.add_router("/v1/produtos", produtos_router)
api.add_router("/escola", escola_router)
api.add_router("/aee", aee_router)
api.add_router("/artico", artico_router)

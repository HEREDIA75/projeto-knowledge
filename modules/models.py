from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


# ==============================================================================
# 1. TRILHAS DE CONHECIMENTO & GAMIFICAÇÃO (KNOWLEDGE HUB)
# ==============================================================================
class Course(models.Model):
    """Representa uma trilha de conhecimento (ex: Redes, C++, SQL, Cibersegurança)."""

    title = models.CharField(max_length=150, verbose_name="Título do Curso")
    slug = models.SlugField(unique=True)
    description = models.TextField(verbose_name="Descrição")
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Curso"
        verbose_name_plural = "Cursos"

    def __str__(self):
        return self.title


class Lesson(models.Model):
    """Representa um módulo ou lição dentro de um curso."""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=150, verbose_name="Título da Lição")
    order = models.PositiveIntegerField(default=1, verbose_name="Ordem")
    content = models.TextField(verbose_name="Conteúdo Teórico / Instruções")

    class Meta:
        ordering = ["course", "order"]
        verbose_name = "Lição"
        verbose_name_plural = "Lições"

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class Challenge(models.Model):
    """Representa um desafio prático de código ou quiz dentro da lição."""

    class Language(models.TextChoices):
        PYTHON = "python", "Python"
        CPP = "cpp", "C++"
        SQL = "sql", "SQL"
        QUIZ = "quiz", "Múltipla Escolha / Quiz"

    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="challenges"
    )
    title = models.CharField(max_length=150, verbose_name="Título do Desafio")
    instructions = models.TextField(verbose_name="Enunciado do Desafio")
    language = models.CharField(
        max_length=20, choices=Language.choices, default=Language.PYTHON
    )
    initial_code = models.TextField(
        blank=True, verbose_name="Código Inicial (Boilerplate)"
    )
    expected_output = models.TextField(
        blank=True, verbose_name="Saída ou Resposta Esperada"
    )
    points = models.PositiveIntegerField(default=10, verbose_name="Pontuação/XP")

    class Meta:
        verbose_name = "Desafio"
        verbose_name_plural = "Desafios"

    def __str__(self):
        return f"{self.lesson.title} - Desafio: {self.title}"


class UserProgress(models.Model):
    """Armazena o progresso e XP acumulado pelos alunos nos desafios."""

    firebase_uid = models.CharField(
        max_length=128, db_index=True, verbose_name="UID Firebase do Aluno"
    )
    challenge = models.ForeignKey(
        Challenge, on_delete=models.CASCADE, related_name="progress_records"
    )
    completed = models.BooleanField(default=False, verbose_name="Concluído")
    submitted_code = models.TextField(blank=True, verbose_name="Código Submetido")
    completed_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["firebase_uid", "challenge"],
                name="unique_user_challenge_progress",
            )
        ]
        verbose_name = "Progresso do Usuário"
        verbose_name_plural = "Progressos dos Usuários"

    def __str__(self):
        return f"Aluno {self.firebase_uid} - Desafio {self.challenge_id} (Concluído: {self.completed})"


# ==============================================================================
# 2. REPLANEJAMENTO ESCOLAR & CONSELHO DE CLASSE (EDUMETRICS PRO)
# ==============================================================================
class RegistroReplanejamento(models.Model):
    """Guarda dados importados via ETL de disciplinas técnicas, AVA/TarefaSP e Mapões SED."""

    class TipoDocumento(models.TextChoices):
        DISCIPLINA_TECNICA = "DISCIPLINA_TECNICA", "Disciplina Técnica"
        MAPAO_CONSELHO = "MAPAO_CONSELHO", "Mapão do Conselho (FGB)"
        AVA_TAREFASP = "AVA_TAREFASP", "Consolidado AVA & TarefaSP"

    escola = models.CharField(
        max_length=255, db_index=True, verbose_name="Nome da Escola"
    )
    turma = models.CharField(
        max_length=100,
        default="2ª Série C - Turma 6082",
        db_index=True,
        verbose_name="Turma",
    )
    tipo_documento = models.CharField(
        max_length=50,
        choices=TipoDocumento.choices,
        default=TipoDocumento.DISCIPLINA_TECNICA,
    )
    bimestre = models.CharField(
        max_length=50, default="4º Bimestre", verbose_name="Bimestre"
    )
    disciplina = models.CharField(
        max_length=150, db_index=True, verbose_name="Disciplina / Aba"
    )

    numero = models.PositiveIntegerField(
        null=True, blank=True, verbose_name="Número da Chamada"
    )
    situacao = models.CharField(max_length=50, default="Ativo", verbose_name="Situação")
    nome_aluno = models.CharField(
        max_length=255, db_index=True, verbose_name="Nome do Estudante"
    )

    # Avaliações Tradicionais e Plataformas SP (0 a 10)
    nota_validators = [MinValueValidator(0.0), MaxValueValidator(10.0)]

    trabalho = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota Trabalho"
    )
    atividades = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota Atividades"
    )
    prova = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota Prova"
    )
    prova_paulista = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota Prova Paulista"
    )
    nota_ava = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota AVA (50%)"
    )
    nota_tarefasp = models.FloatField(
        default=0.0, validators=nota_validators, verbose_name="Nota TarefaSP (50%)"
    )
    rascunhos_tarefasp = models.PositiveIntegerField(
        default=0, verbose_name="Tarefas em Rascunho"
    )
    media_final = models.FloatField(
        default=0.0,
        db_index=True,
        validators=nota_validators,
        verbose_name="Média Final",
    )

    # Presença / Absenteísmo
    faltas_totais = models.FloatField(default=0.0, verbose_name="Total Faltas")
    frequencia_pct = models.CharField(
        max_length=20, default="100%", verbose_name="Frequência (%)"
    )

    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["escola", "turma", "bimestre"]),
            models.Index(fields=["nome_aluno", "disciplina"]),
        ]
        verbose_name = "Registro de Replanejamento"
        verbose_name_plural = "Registros de Replanejamento"

    def calcular_media_consolidada(self) -> float:
        """Retorna a média ponderada AVA (50%) + TarefaSP (50%) quando aplicável."""
        if self.nota_ava > 0 or self.nota_tarefasp > 0:
            return round((self.nota_ava * 0.5) + (self.nota_tarefasp * 0.5), 2)
        return self.media_final

    def __str__(self):
        return f"{self.nome_aluno} - {self.disciplina} ({self.turma}): Média {self.media_final}"


# ==============================================================================
# 3. EDUCAÇÃO ESPECIAL, INCLUSIVA & LIBRAS (AEE)
# ==============================================================================
class RelatorioAEELibras(models.Model):
    """Ficha de acompanhamento pedagógico AEE / Libras persistida na nuvem."""

    escola = models.CharField(
        max_length=255, default="E.E. Prof. Walkir Vergani", verbose_name="Escola"
    )
    nome_estudante = models.CharField(
        max_length=255, db_index=True, verbose_name="Nome do Estudante"
    )
    turma_serie = models.CharField(max_length=100, verbose_name="Turma / Série")
    data_observacao = models.DateField(verbose_name="Data da Observação")
    docente_responsavel = models.CharField(
        max_length=255,
        default="Prof. Wanderson Tadeu Heredia",
        verbose_name="Docente Responsável",
    )
    modalidade_atendimento = models.CharField(
        max_length=100,
        default="AEE / Intérprete de Libras",
        verbose_name="Modalidade de Atendimento",
    )
    comunicacao_libras = models.TextField(
        blank=True, verbose_name="Domínio e Uso de Libras / Comunicação"
    )
    adaptacoes_curriculares = models.TextField(
        blank=True, verbose_name="Adaptações Curriculares e Recursos Acessíveis"
    )
    interacao_autonomia = models.TextField(
        blank=True, verbose_name="Interação Social e Autonomia"
    )
    encaminhamentos = models.TextField(
        blank=True, verbose_name="Encaminhamentos e Recomposição"
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-data_observacao", "-criado_em"]
        verbose_name = "Relatório AEE / Libras"
        verbose_name_plural = "Relatórios AEE / Libras"

    def __str__(self):
        return f"AEE/Libras: {self.nome_estudante} ({self.data_observacao})"


# ==============================================================================
# 4. EXPEDIÇÃO ÁRTICO 2027 & PORTFÓLIO INTERDISCIPLINAR
# ==============================================================================
class TrechoExpedicao(models.Model):
    """Roteiro logístico e interdisciplinar da Expedição Ártico 2027."""

    class StatusHospedagem(models.TextChoices):
        CONFIRMADO = "Confirmado", "Confirmado"
        PENDENTE = "Pendente", "Pendente"
        EM_COTACAO = "Em Cotação", "Em Cotação"

    ordem = models.PositiveIntegerField(unique=True, verbose_name="Ordem do Trecho")
    data_inicio = models.CharField(max_length=30, verbose_name="Data Início")
    data_fim = models.CharField(max_length=30, verbose_name="Data Fim")
    origem = models.CharField(max_length=120, verbose_name="Origem")
    destino = models.CharField(max_length=120, verbose_name="Destino")
    pais = models.CharField(max_length=80, verbose_name="País")
    modal_transporte = models.CharField(
        max_length=100, verbose_name="Modal de Transporte"
    )
    hospedagem_nome = models.CharField(
        max_length=200, blank=True, verbose_name="Hospedagem"
    )
    hospedagem_status = models.CharField(
        max_length=50,
        choices=StatusHospedagem.choices,
        default=StatusHospedagem.PENDENTE,
        verbose_name="Status Hospedagem",
    )
    custo_estimado_eur = models.FloatField(
        default=0.0, verbose_name="Custo Estimado (EUR)"
    )
    link_mapa = models.URLField(blank=True, verbose_name="Link Google Maps")
    notas_pedagogicas = models.TextField(
        blank=True, verbose_name="Conexão Interdisciplinar / Notas"
    )

    class Meta:
        ordering = ["ordem"]
        verbose_name = "Trecho Expedição Ártico"
        verbose_name_plural = "Trechos Expedição Ártico"

    def __str__(self):
        return f"#{self.ordem} {self.origem} -> {self.destino} ({self.pais})"

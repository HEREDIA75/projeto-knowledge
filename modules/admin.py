from django.contrib import admin
from .models import (
    Challenge,
    Course,
    Lesson,
    RegistroReplanejamento,
    RelatorioAEELibras,
    TrechoExpedicao,
    UserProgress,
)


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1


class ChallengeInline(admin.TabularInline):
    model = Challenge
    extra = 1


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_active", "created_at")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [LessonInline]


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "order")
    list_filter = ("course",)
    inlines = [ChallengeInline]


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("title", "lesson", "language", "points")
    list_filter = ("language", "lesson__course")


@admin.register(UserProgress)
class UserProgressAdmin(admin.ModelAdmin):
    list_display = ("firebase_uid", "challenge", "completed", "completed_at")
    list_filter = ("completed",)


@admin.register(RegistroReplanejamento)
class RegistroReplanejamentoAdmin(admin.ModelAdmin):
    list_display = (
        "nome_aluno",
        "turma",
        "disciplina",
        "escola",
        "media_final",
        "rascunhos_tarefasp",
        "situacao",
    )
    list_filter = ("escola", "turma", "bimestre", "tipo_documento", "disciplina")
    search_fields = ("nome_aluno", "disciplina", "escola", "turma")


@admin.register(RelatorioAEELibras)
class RelatorioAEELibrasAdmin(admin.ModelAdmin):
    list_display = (
        "nome_estudante",
        "turma_serie",
        "escola",
        "data_observacao",
        "modalidade_atendimento",
    )
    list_filter = ("escola", "turma_serie", "modalidade_atendimento")
    search_fields = ("nome_estudante", "comunicacao_libras", "encaminhamentos")


@admin.register(TrechoExpedicao)
class TrechoExpedicaoAdmin(admin.ModelAdmin):
    list_display = (
        "ordem",
        "origem",
        "destino",
        "pais",
        "data_inicio",
        "hospedagem_status",
        "custo_estimado_eur",
    )
    list_filter = ("pais", "hospedagem_status")
    ordering = ("ordem",)

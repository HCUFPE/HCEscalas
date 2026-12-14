<template>
  <div class="space-y-6">
    <!-- Banner Principal: HC Escalas | Consulta Pública -->
    <div class="bg-white rounded-2xl border border-gray-200 shadow-xs p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
      <div class="space-y-1">
        <div class="flex items-center gap-2.5 flex-wrap">
          <h1 class="text-xl sm:text-2xl font-black text-paper-sidebar tracking-tight">
            HC Escalas | Consulta Pública
          </h1>
        </div>
        <p class="text-xs sm:text-sm text-gray-600">
          Consulte as escalas mensais publicadas por Unidade, Posto de Serviço, Colaborador, Mês e Ano, com visualização web, impressão e geração de PDF.
        </p>
      </div>

      <!-- Ações Rápidas: Visualização / Impressão / PDF -->
      <div class="flex flex-wrap items-center gap-2">
        <button
          type="button"
          @click="consultarEscalas"
          class="px-3.5 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-1.5 cursor-pointer border bg-paper-primary text-white border-paper-primary shadow-xs"
        >
          <TableCellsIcon class="h-4 w-4" />
          <span>Visualização Web ({{ escalasPublicadas.length }})</span>
        </button>

        <button
          type="button"
          @click="imprimirEscalaPublicada"
          :disabled="escalasPublicadas.length === 0"
          class="px-3.5 py-2 rounded-xl text-xs font-bold bg-white hover:bg-gray-50 text-gray-800 border border-gray-300 transition-all flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
          title="Imprimir escala publicada em formato institucional A4 Paisagem"
        >
          <PrinterIcon class="h-4 w-4 text-paper-primary" />
          <span>Impressão</span>
        </button>

        <button
          type="button"
          @click="exportarPdfEscalaPublicada"
          :disabled="escalasPublicadas.length === 0"
          class="px-3.5 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-700 text-white transition-all flex items-center gap-1.5 cursor-pointer shadow-xs disabled:opacity-50"
          title="Gerar / Salvar PDF oficial da escala publicada"
        >
          <DocumentArrowDownIcon class="h-4 w-4" />
          <span>Gerar PDF</span>
        </button>
      </div>
    </div>

    <!-- Card: Filtros da Consulta -->
    <div class="bg-white rounded-2xl border border-gray-200 shadow-xs p-5 space-y-4">
      <div class="flex flex-wrap items-center justify-between gap-2 border-b border-gray-100 pb-3">
        <div class="flex items-center gap-2">
          <MagnifyingGlassIcon class="h-5 w-5 text-paper-primary" />
          <h2 class="text-sm font-bold uppercase tracking-wider text-paper-sidebar">Filtros da Consulta</h2>
        </div>

        <!-- Atalhos de Competências com Escalas Publicadas (Escalas Anteriores / Vigentes) -->
        <div v-if="competenciasDisponiveis.length > 0" class="flex items-center gap-1.5 flex-wrap">
          <span class="text-[11px] font-semibold text-gray-500">Períodos com publicação:</span>
          <button
            v-for="comp in competenciasDisponiveis.slice(0, 6)"
            :key="`${comp.mes}-${comp.ano}`"
            type="button"
            @click="selecionarCompetencia(comp.mes, comp.ano)"
            class="px-2.5 py-0.5 rounded-full text-[11px] font-bold transition-colors cursor-pointer border"
            :class="(filtroMes === comp.mes && filtroAno === comp.ano) ? 'bg-emerald-600 text-white border-emerald-600' : 'bg-emerald-50 text-emerald-800 border-emerald-200 hover:bg-emerald-100'"
          >
            {{ mesesNomes[comp.mes - 1] }}/{{ comp.ano }} ({{ comp.total_publicadas }})
          </button>
        </div>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 items-end">
        <!-- 1. Unidade Organizacional (UORG) -->
        <div class="space-y-1">
          <label class="block text-xs font-bold uppercase text-gray-600">Unidade Organizacional</label>
          <select
            v-model="filtroUnidadeId"
            @change="onUnidadeChange"
            class="form-control text-xs font-medium w-full"
          >
            <option :value="undefined">Todas as Unidades Publicadas</option>
            <option v-for="u in unidadesOrdenadas" :key="u.id" :value="u.id">
              {{ u.nome }}
            </option>
          </select>
        </div>

        <!-- 2. Posto de Serviço -->
        <div class="space-y-1">
          <label class="block text-xs font-bold uppercase text-gray-600">Posto de Serviço</label>
          <select
            v-model="filtroPostoId"
            @change="consultarEscalas"
            class="form-control text-xs font-medium w-full"
          >
            <option :value="undefined">Todos os Postos de Serviço</option>
            <option v-for="p in postosFiltrados" :key="p.id" :value="p.id">
              {{ p.nome }}
            </option>
          </select>
        </div>

        <!-- 3. Colaborador (Pesquisar por Nome ou SIAPE) -->
        <div class="space-y-1">
          <label class="block text-xs font-bold uppercase text-gray-600">Colaborador</label>
          <div class="relative">
            <input
              v-model="filtroColaborador"
              @keyup.enter="consultarEscalas"
              @input="onColaboradorInput"
              type="text"
              placeholder="Pesquisar nome ou matrícula/SIAPE..."
              class="form-control text-xs font-medium w-full pr-7"
            />
            <span
              v-if="filtroColaborador"
              @click="limparColaborador"
              class="absolute right-2.5 top-2.5 text-gray-400 hover:text-gray-600 cursor-pointer text-xs"
            >
              ✕
            </span>
          </div>
        </div>

        <!-- 4. Mês e 5. Ano -->
        <div class="grid grid-cols-2 gap-2">
          <div class="space-y-1">
            <label class="block text-xs font-bold uppercase text-gray-600">Mês</label>
            <select
              v-model="filtroMes"
              @change="consultarEscalas"
              class="form-control text-xs font-bold w-full"
            >
              <option v-for="(nome, idx) in mesesNomes" :key="idx + 1" :value="idx + 1">
                {{ nome }}
              </option>
            </select>
          </div>
          <div class="space-y-1">
            <label class="block text-xs font-bold uppercase text-gray-600">Ano</label>
            <select
              v-model="filtroAno"
              @change="consultarEscalas"
              class="form-control text-xs font-bold w-full"
            >
              <option v-for="ano in anosDisponiveis" :key="ano" :value="ano">
                {{ ano }}
              </option>
            </select>
          </div>
        </div>

        <!-- Botões Consultar / Limpar -->
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="consultarEscalas"
            class="flex-1 bg-paper-primary hover:bg-paper-primary-hover text-white px-4 py-2 rounded-lg text-xs font-bold transition-colors shadow-xs cursor-pointer flex items-center justify-center gap-1.5"
          >
            <MagnifyingGlassIcon class="h-4 w-4" />
            <span>Consultar</span>
          </button>
          <button
            type="button"
            @click="limparFiltros"
            class="bg-gray-100 hover:bg-gray-200 text-gray-700 px-3 py-2 rounded-lg text-xs font-bold transition-colors cursor-pointer"
          >
            Limpar
          </button>
        </div>
      </div>
    </div>

    <!-- ========================================================================= -->
    <!-- RESULTADO: ESCALA PUBLICADA • VISUALIZAÇÃO WEB                            -->
    <!-- ========================================================================= -->
    <div class="bg-white rounded-2xl border border-gray-200 shadow-xs overflow-hidden">
      <!-- Cabeçalho do Resultado -->
      <div class="bg-paper-sidebar text-white px-5 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div class="flex items-center gap-2.5 flex-wrap">
          <h3 class="font-bold text-sm">
            Resultado · {{ unidadeSelecionadaNome }}
            <template v-if="postoSelecionadoNome"> · Posto: {{ postoSelecionadoNome }}</template>
            · {{ mesesNomes[filtroMes - 1] }} / {{ filtroAno }}
          </h3>
          <span class="px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-500/25 text-emerald-200 border border-emerald-400/40">
            {{ escalasPublicadas.length }} escala(s) publicada(s)
          </span>
        </div>

        <div class="flex items-center gap-2 text-xs text-blue-200">
          <span>Escala publicada • Visualização • Impressão • PDF</span>
        </div>
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="p-16 text-center text-gray-500">
        <div class="w-8 h-8 border-4 border-paper-primary border-t-transparent rounded-full animate-spin mx-auto mb-3"></div>
        <p class="text-sm font-medium">Consultando escalas oficialmente publicadas...</p>
      </div>

      <!-- Empty State -->
      <div v-else-if="escalasPublicadas.length === 0" class="p-14 text-center space-y-2">
        <p class="text-base font-bold text-gray-700">
          Nenhuma escala publicada encontrada para os filtros informados ({{ mesesNomes[filtroMes - 1] }}/{{ filtroAno }}).
        </p>
        <p class="text-xs text-gray-500 max-w-xl mx-auto">
          Esta página disponibiliza exclusivamente escalas que já concluíram o fluxo de aprovação e foram <b>homologadas e publicadas pela DIVGP</b>. Escalas ainda em elaboração ou revisão não são exibidas.
        </p>
        <div v-if="competenciasDisponiveis.length > 0" class="pt-3">
          <p class="text-xs font-bold text-paper-primary mb-2">Experimente selecionar um dos períodos com escalas publicadas:</p>
          <div class="flex flex-wrap items-center justify-center gap-2">
            <button
              v-for="comp in competenciasDisponiveis"
              :key="`empty-${comp.mes}-${comp.ano}`"
              type="button"
              @click="selecionarCompetencia(comp.mes, comp.ano)"
              class="px-3 py-1.5 rounded-lg text-xs font-bold bg-emerald-50 hover:bg-emerald-100 text-emerald-900 border border-emerald-300 cursor-pointer"
            >
              📅 {{ mesesNomes[comp.mes - 1] }} / {{ comp.ano }} ({{ comp.total_publicadas }} publicada(s))
            </button>
          </div>
        </div>
      </div>

      <!-- Matriz Web da Escala Publicada -->
      <div v-else class="overflow-x-auto">
        <table class="w-full text-xs text-left border-collapse">
          <thead class="bg-gray-100 text-gray-700 uppercase font-bold text-[10.5px] border-b border-gray-200 select-none">
            <tr>
              <th class="px-3 py-2.5 sticky left-0 bg-gray-100 z-10 border-r border-gray-200 min-w-[330px] max-w-[360px]">
                Colaborador (SIAPE · Nome · Cargo · Unidade/Posto)
              </th>
              <th
                v-for="dia in totalDiasMes"
                :key="dia"
                class="px-1 py-2 text-center border-r border-gray-200 min-w-[32px]"
                :class="isWeekend(dia) ? 'bg-gray-200/70 text-gray-800' : ''"
              >
                <div>{{ dia }}</div>
                <div class="text-[9px] font-normal text-gray-500">{{ getDiaSemanaSigla(dia) }}</div>
              </th>
              <th class="px-2.5 py-2.5 text-center border-r border-gray-200 min-w-[95px]">
                CH Mensal
              </th>
              <th class="px-2.5 py-2.5 text-left border-r border-gray-200 min-w-[180px]">
                Elaborado por
              </th>
              <th class="px-2.5 py-2.5 text-left border-r border-gray-200 min-w-[180px]">
                Revisado por
              </th>
              <th class="px-2.5 py-2.5 text-center min-w-[130px]">
                Publicação
              </th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr
              v-for="row in escalasPublicadas"
              :key="`${row.funcionario_id}-${row.unidade_id}-${row.posto_id || 0}`"
              class="hover:bg-blue-50/30 transition-colors"
            >
              <!-- Colaborador / Unidade / Posto -->
              <td class="px-3 py-2 sticky left-0 bg-white z-10 border-r border-gray-200">
                <div class="font-bold text-gray-900 text-[11px] leading-tight">
                  {{ row.matricula }} - {{ row.nome }}
                </div>
                <div class="text-[10px] text-gray-600 font-medium mt-0.5">
                  {{ row.cargo }} · <span class="text-paper-primary font-semibold">{{ row.unidade_nome }}</span>
                  <span v-if="row.posto_nome && row.posto_nome !== 'Geral'" class="text-gray-500"> ({{ row.posto_nome }})</span>
                </div>
              </td>

              <!-- Dias do Mês -->
              <td
                v-for="diaItem in row.dias"
                :key="diaItem.dia"
                class="px-0.5 py-1.5 text-center border-r border-gray-100"
                :class="isWeekend(diaItem.dia) ? 'bg-gray-50/80' : ''"
              >
                <div
                  v-if="diaItem.sigla || (diaItem.outras_alocacoes && diaItem.outras_alocacoes.length > 0)"
                  class="flex flex-col items-center justify-center gap-0.5"
                >
                  <span
                    v-if="diaItem.sigla"
                    class="inline-block py-0.5 rounded font-bold shadow-2xs"
                    :class="[
                      getSiglaBadgeClass(diaItem.sigla),
                      diaItem.sigla.length > 3 ? 'px-1 text-[8.5px]' : 'w-6 text-[10px]'
                    ]"
                    :title="getDiaTooltip(diaItem)"
                  >
                    {{ diaItem.sigla }}
                  </span>
                  <template v-if="diaItem.outras_alocacoes && diaItem.outras_alocacoes.length > 0">
                    <span
                      v-for="(outraAloc, oIdx) in diaItem.outras_alocacoes"
                      :key="oIdx"
                      class="inline-flex items-center justify-center min-w-[24px] px-0.5 py-0.2 rounded text-[8.5px] font-bold bg-teal-50 text-teal-800 border border-dashed border-teal-400 cursor-help leading-tight"
                      :title="`Alocado em ${outraAloc.unidade_nome}: ${outraAloc.sigla}`"
                    >
                      {{ outraAloc.sigla }}
                    </span>
                  </template>
                </div>
                <span
                  v-else-if="diaItem.is_ferias"
                  class="inline-block w-6 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700"
                  title="Férias Regulamentares"
                >
                  FE
                </span>
                <span
                  v-else-if="diaItem.is_feriado"
                  class="inline-block w-6 py-0.5 rounded text-[9px] font-bold bg-rose-50 text-rose-700 border border-rose-200"
                  :title="`Feriado: ${diaItem.feriado_nome || 'Feriado Oficial'}`"
                >
                  FR
                </span>
                <span v-else class="text-gray-300">-</span>
              </td>

              <!-- Carga Horária -->
              <td class="px-2 py-2 text-center border-r border-gray-200 font-mono font-bold text-[11px] text-gray-800 whitespace-nowrap">
                {{ row.total_horas_escaladas || 0 }}h
              </td>

              <!-- Elaborador (Último Chefe de Posto: Nome e Login) -->
              <td class="px-2.5 py-2 border-r border-gray-200 align-middle">
                <template v-if="row.elaborador_posto_login || row.elaborador_posto_nome">
                  <div v-if="row.elaborador_posto_nome" class="font-semibold text-gray-900 text-[10.5px] leading-tight">
                    {{ row.elaborador_posto_nome }}
                  </div>
                  <div v-if="row.elaborador_posto_login" class="font-mono text-[10px] text-paper-primary mt-0.5">
                    {{ row.elaborador_posto_login }}
                  </div>
                </template>
                <span v-else class="text-gray-400 text-[10px] italic">-</span>
              </td>

              <!-- Último Chefe de Unidade (Nome e Login) -->
              <td class="px-2.5 py-2 border-r border-gray-200 align-middle">
                <template v-if="row.chefe_unidade_login || row.chefe_unidade_nome">
                  <div v-if="row.chefe_unidade_nome" class="font-semibold text-gray-900 text-[10.5px] leading-tight">
                    {{ row.chefe_unidade_nome }}
                  </div>
                  <div v-if="row.chefe_unidade_login" class="font-mono text-[10px] text-indigo-700 mt-0.5">
                    {{ row.chefe_unidade_login }}
                  </div>
                </template>
                <span v-else class="text-gray-400 text-[10px] italic">-</span>
              </td>

              <!-- Dados da Publicação Oficial -->
              <td class="px-2 py-2 text-center whitespace-nowrap">
                <span class="px-2 py-0.5 rounded-full text-[9.5px] font-bold bg-emerald-100 text-emerald-900 border border-emerald-300">
                  🟢 Publicada
                </span>
                <div v-if="row.data_publicacao" class="text-[9px] text-gray-500 font-mono mt-0.5">
                  {{ formatDateTimeBR(row.data_publicacao) }}
                </div>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Quadro de Legendas e Horários dos Códigos Utilizados -->
        <div class="p-4 bg-slate-50 border-t border-gray-200 space-y-2">
          <p class="text-[11px] font-bold uppercase text-gray-700">Legenda de Códigos e Horários de Turno:</p>
          <div class="flex flex-wrap gap-2 text-[11px]">
            <div
              v-for="leg in legendasUtilizadasNaTela"
              :key="leg.sigla"
              class="px-2.5 py-1 rounded-lg bg-white border border-gray-200 shadow-2xs flex items-center gap-1.5"
            >
              <span class="px-1.5 py-0.5 rounded text-[10px] font-bold" :class="getSiglaBadgeClass(leg.sigla)">
                {{ leg.sigla }}
              </span>
              <span class="text-gray-700 font-medium">{{ leg.descricao }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import {
  MagnifyingGlassIcon,
  PrinterIcon,
  DocumentArrowDownIcon,
  TableCellsIcon
} from '@heroicons/vue/24/outline';
import gradeService from '../services/gradeService';

const mesesNomes = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
];
const diasSemanaSiglas = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const anosDisponiveis = [2024, 2025, 2026, 2027, 2028];

const now = new Date();
const filtroMes = ref<number>(now.getMonth() + 1);
const filtroAno = ref<number>(now.getFullYear());
const filtroUnidadeId = ref<number | undefined>(undefined);
const filtroPostoId = ref<number | undefined>(undefined);
const filtroColaborador = ref<string>('');

const loading = ref<boolean>(false);

const unidadesOpcoes = ref<any[]>([]);
const postosOpcoes = ref<any[]>([]);
const escalasCatalogo = ref<any[]>([]);
const legendasCatalogo = ref<any[]>([]);
const competenciasDisponiveis = ref<Array<{ mes: number; ano: number; total_publicadas: number }>>([]);

const escalasPublicadas = ref<any[]>([]);

const totalDiasMes = computed(() => new Date(filtroAno.value, filtroMes.value, 0).getDate());

const isWeekend = (dia: number): boolean => {
  const dt = new Date(filtroAno.value, filtroMes.value - 1, dia);
  return dt.getDay() === 0 || dt.getDay() === 6;
};

const getDiaSemanaSigla = (dia: number): string => {
  const dt = new Date(filtroAno.value, filtroMes.value - 1, dia);
  return diasSemanaSiglas[dt.getDay()];
};

const unidadesOrdenadas = computed(() => {
  return [...unidadesOpcoes.value].sort((a, b) => {
    if (a.possui_publicadas !== b.possui_publicadas) {
      return a.possui_publicadas ? -1 : 1;
    }
    return (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' });
  });
});

const postosFiltrados = computed(() => {
  let list = [...postosOpcoes.value];
  if (filtroUnidadeId.value) {
    const targetId = Number(filtroUnidadeId.value);
    list = list.filter(
      p =>
        Number(p.uorg_id) === targetId ||
        (Array.isArray(p.uorg_ids) && p.uorg_ids.map(Number).includes(targetId))
    );
  }
  return list.sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }));
});

const unidadeSelecionadaNome = computed(() => {
  if (!filtroUnidadeId.value) return 'Todas as Unidades Publicadas';
  const found = unidadesOpcoes.value.find(u => Number(u.id) === Number(filtroUnidadeId.value));
  return found ? found.nome : 'Unidade Selecionada';
});

const postoSelecionadoNome = computed(() => {
  if (!filtroPostoId.value) return '';
  const found = postosOpcoes.value.find(p => Number(p.id) === Number(filtroPostoId.value));
  return found ? found.nome : '';
});

const formatDateTimeBR = (isoStr?: string | null): string => {
  if (!isoStr) return '';
  try {
    const dt = new Date(isoStr);
    if (isNaN(dt.getTime())) return String(isoStr);
    return dt.toLocaleString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  } catch {
    return String(isoStr);
  }
};

const getSiglaBadgeClass = (sigla?: string | null): string => {
  if (!sigla) return 'bg-gray-100 text-gray-600';
  const s = sigla.trim().toUpperCase();
  if (s === 'FE' || s.startsWith('FE')) return 'bg-rose-100 text-rose-800 border border-rose-300';
  if (s === 'FR' || s === 'FD' || s === 'FD0' || s === 'FER') return 'bg-rose-50 text-rose-700 border border-rose-200';
  if (s === 'ABONO' || s.startsWith('AB')) return 'bg-cyan-100 text-cyan-900 border border-cyan-300';
  if (s.startsWith('M')) return 'bg-blue-100 text-blue-800 border border-blue-200';
  if (s.startsWith('T')) return 'bg-amber-100 text-amber-800 border border-amber-200';
  if (s.startsWith('N') || s === 'SN') return 'bg-purple-100 text-purple-800 border border-purple-200';
  if (s.startsWith('D') || s === 'SD') return 'bg-emerald-100 text-emerald-800 border border-emerald-200';
  return 'bg-slate-100 text-slate-800 border border-slate-300';
};

const getDescricaoCodigo = (sigla: string): string => {
  const s = sigla.trim().toUpperCase();
  if (s === 'FE') return 'Férias Regulamentares';
  if (s === 'FR') return 'Feriado Oficial';
  if (s === 'F') return 'Folga';
  if (s === 'ABONO') return 'Abono (Carga horária correspondente ao dia do colaborador)';
  const esc = escalasCatalogo.value.find(e => (e.sigla || '').toUpperCase() === s || (e.codigo || '').toUpperCase() === s);
  if (esc) {
    const horario = (esc.inicio_jornada && esc.fim_jornada) ? ` (${esc.inicio_jornada} às ${esc.fim_jornada})` : '';
    return `${esc.descricao || esc.nome || s}${horario}`;
  }
  const leg = legendasCatalogo.value.find(l => (l.sigla || '').toUpperCase() === s);
  if (leg) return leg.descricao || leg.nome || s;
  return s;
};

const getDiaTooltip = (diaItem: any): string => {
  if (!diaItem?.sigla) return '';
  return `${diaItem.sigla} — ${getDescricaoCodigo(diaItem.sigla)}${diaItem.horas ? ` · ${diaItem.horas}h` : ''}`;
};

const legendasUtilizadasNaTela = computed(() => {
  const setSiglas = new Set<string>();
  escalasPublicadas.value.forEach(row => {
    (row.dias || []).forEach((d: any) => {
      if (d.sigla) setSiglas.add(d.sigla.trim().toUpperCase());
      else if (d.is_ferias) setSiglas.add('FE');
      else if (d.is_feriado) setSiglas.add('FR');
    });
  });
  return Array.from(setSiglas).sort().map(sigla => ({
    sigla,
    descricao: getDescricaoCodigo(sigla)
  }));
});

const carregarOpcoes = async () => {
  try {
    const res = await gradeService.getOpcoesConsultaPublica();
    unidadesOpcoes.value = res.unidades || [];
    postosOpcoes.value = res.postos || [];
    escalasCatalogo.value = res.escalas || [];
    legendasCatalogo.value = res.legendas || [];
    competenciasDisponiveis.value = res.competencias_publicadas || [];

    // Se o mês/ano atual não tiver publicações mas houver competência publicada recente, seleciona automaticamente a mais recente
    const atualTem = competenciasDisponiveis.value.some(c => c.mes === filtroMes.value && c.ano === filtroAno.value);
    if (!atualTem && competenciasDisponiveis.value.length > 0) {
      filtroMes.value = competenciasDisponiveis.value[0].mes;
      filtroAno.value = competenciasDisponiveis.value[0].ano;
    }
  } catch (err) {
    console.error('Erro ao carregar opções da consulta pública:', err);
  }
};

const consultarEscalas = async () => {
  loading.value = true;
  try {
    const res = await gradeService.getConsultaPublicaEscalas({
      mes: filtroMes.value,
      ano: filtroAno.value,
      unidade_id: filtroUnidadeId.value,
      posto_id: filtroPostoId.value,
      colaborador: filtroColaborador.value.trim() || undefined,
      incluir_subordinadas: true
    });
    escalasPublicadas.value = res.escalas || [];
  } catch (err) {
    console.error('Erro na consulta pública de escalas:', err);
    escalasPublicadas.value = [];
  } finally {
    loading.value = false;
  }
};

const selecionarCompetencia = async (mes: number, ano: number) => {
  filtroMes.value = mes;
  filtroAno.value = ano;
  await consultarEscalas();
};

const onUnidadeChange = () => {
  filtroPostoId.value = undefined;
  consultarEscalas();
};

let searchTimer: any = null;
const onColaboradorInput = () => {
  if (searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(() => {
    consultarEscalas();
  }, 300);
};

const limparColaborador = () => {
  filtroColaborador.value = '';
  consultarEscalas();
};

const limparFiltros = () => {
  filtroUnidadeId.value = undefined;
  filtroPostoId.value = undefined;
  filtroColaborador.value = '';
  consultarEscalas();
};

// =========================================================================
// IMPRESSÃO E GERAÇÃO DE PDF INSTITUCIONAL (A4 PAISAGEM)
// =========================================================================
const gerarDocumentoImpressaoPdf = (autoPrint: boolean = true) => {
  if (escalasPublicadas.value.length === 0) return;

  const numDias = totalDiasMes.value;
  const mesNome = mesesNomes[filtroMes.value - 1];
  const anoVal = filtroAno.value;
  const unidTitulo = unidadeSelecionadaNome.value;
  const postoTitulo = postoSelecionadoNome.value ? ` · Posto: ${postoSelecionadoNome.value}` : '';
  const versaoInfo = `Emitido em: ${new Date().toLocaleString('pt-BR')}`;

  let headersDiasHtml = '';
  for (let d = 1; d <= numDias; d++) {
    const wk = isWeekend(d);
    headersDiasHtml += `<th style="background:${wk ? '#e2e8f0' : '#f8fafc'}; padding:3px 2px; text-align:center; font-size:9px; border:1px solid #cbd5e1;">${d}<br/><span style="font-weight:normal; font-size:8px;">${getDiaSemanaSigla(d)}</span></th>`;
  }

  const escapeHtml = (value?: string | null): string => {
    if (!value) return '';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  const formatResponsavelPdfHtml = (nome?: string | null, login?: string | null): string => {
    const nomeEsc = escapeHtml(nome);
    const loginEsc = escapeHtml(login);
    if (!nomeEsc && !loginEsc) return '<span style="color:#94a3b8;">-</span>';
    if (nomeEsc && loginEsc) {
      return `<b>${nomeEsc}</b><br/><span style="font-size:8px; color:#475569; font-family:monospace;">${loginEsc}</span>`;
    }
    return `<b>${nomeEsc || loginEsc}</b>`;
  };

  let rowsHtml = '';
  escalasPublicadas.value.forEach(row => {
    let diasCells = '';
    (row.dias || []).forEach((d: any) => {
      const wk = isWeekend(d.dia);
      const val = d.sigla || (d.is_ferias ? 'FE' : (d.is_feriado ? 'FR' : '-'));
      const bg = d.is_ferias ? '#ffe4e6' : (wk ? '#f1f5f9' : '#ffffff');
      diasCells += `<td style="background:${bg}; padding:3px 1px; text-align:center; font-size:8.5px; font-weight:bold; border:1px solid #cbd5e1;">${escapeHtml(val)}</td>`;
    });

    rowsHtml += `
      <tr>
        <td style="padding:3px 5px; font-size:9px; border:1px solid #cbd5e1; white-space:nowrap;">
          <b>${escapeHtml(row.matricula)} - ${escapeHtml(row.nome)}</b><br/>
          <span style="font-size:8px; color:#475569;">${escapeHtml(row.cargo)} · ${escapeHtml(row.unidade_nome)}${row.posto_nome ? ' (' + escapeHtml(row.posto_nome) + ')' : ''}</span>
        </td>
        ${diasCells}
        <td style="padding:3px; text-align:center; font-size:9px; font-weight:bold; border:1px solid #cbd5e1; white-space:nowrap;">
          ${row.total_horas_escaladas || 0}h
        </td>
        <td style="padding:3px 5px; font-size:8.5px; line-height:1.2; border:1px solid #cbd5e1;">
          ${formatResponsavelPdfHtml(row.elaborador_posto_nome, row.elaborador_posto_login)}
        </td>
        <td style="padding:3px 5px; font-size:8.5px; line-height:1.2; border:1px solid #cbd5e1;">
          ${formatResponsavelPdfHtml(row.chefe_unidade_nome, row.chefe_unidade_login)}
        </td>
      </tr>
    `;
  });

  const legendasHtml = legendasUtilizadasNaTela.value
    .map(l => `<span style="display:inline-block; margin-right:10px; margin-bottom:4px; padding:2px 6px; border:1px solid #cbd5e1; border-radius:4px; font-size:8.5px; background:#f8fafc;"><b>${l.sigla}</b>: ${l.descricao}</span>`)
    .join('');

  const htmlDoc = `
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="UTF-8" />
      <title>HC Escalas - Escala Oficial Publicada - ${unidTitulo} - ${mesNome}/${anoVal}</title>
      <style>
        @page { size: A4 landscape; margin: 10mm; }
        body { font-family: Arial, Helvetica, sans-serif; color: #0f172a; margin: 0; padding: 12px; }
        .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1e3a8a; padding-bottom: 8px; margin-bottom: 10px; }
        .title { font-size: 14px; font-weight: bold; color: #1e3a8a; }
        .subtitle { font-size: 11px; color: #334155; margin-top: 2px; }
        .meta { text-align: right; font-size: 10px; color: #334155; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 10px; }
        .legend-box { border-top: 1px solid #cbd5e1; padding-top: 8px; margin-top: 8px; font-size: 9px; }
        @media print { .no-print { display: none !important; } }
      </style>
    </head>
    <body>
      <div class="no-print" style="margin-bottom:12px; padding:8px 12px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:8px; display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:12px; color:#1e3a8a;"><b>Visualização de Impressão / Exportação PDF</b> — Selecione "Salvar como PDF" ou sua impressora na caixa de diálogo.</span>
        <button onclick="window.print()" style="background:#1d4ed8; color:white; border:none; padding:6px 14px; border-radius:6px; font-weight:bold; cursor:pointer;">Imprimir / Salvar PDF</button>
      </div>
      <div class="header">
        <div>
          <div class="title">HOSPITAL DAS CLÍNICAS DA UFPE / EBSERH — DIVISÃO DE GESTÃO DE PESSOAS (DIVGP)</div>
          <div class="subtitle">HC Escalas | Consulta Pública · Escala Mensal Oficialmente Publicada · <b>${unidTitulo}${postoTitulo}</b></div>
        </div>
        <div class="meta">
          <div><b>Competência: ${mesNome} / ${anoVal}</b></div>
          <div>${versaoInfo}</div>
          <div>Status: <b>PUBLICADA (OFICIAL)</b></div>
        </div>
      </div>
      <table>
        <thead>
          <tr>
            <th style="background:#f8fafc; padding:4px 6px; text-align:left; font-size:9.5px; border:1px solid #cbd5e1;">Profissional (SIAPE · Nome · Cargo · Lotação)</th>
            ${headersDiasHtml}
            <th style="background:#f8fafc; padding:4px; text-align:center; font-size:9px; border:1px solid #cbd5e1;">CH</th>
            <th style="background:#f8fafc; padding:4px 5px; text-align:left; font-size:9px; border:1px solid #cbd5e1;">Elaborado por</th>
            <th style="background:#f8fafc; padding:4px 5px; text-align:left; font-size:9px; border:1px solid #cbd5e1;">Revisado por</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHtml}
        </tbody>
      </table>
      <div class="legend-box">
        <div style="font-weight:bold; margin-bottom:4px;">LEGENDA DE CÓDIGOS DE ESCALA E TURNOS:</div>
        <div>${legendasHtml}</div>
      </div>
    </body>
    </html>
  `;

  const printWin = window.open('', '_blank', 'width=1200,height=800');
  if (printWin) {
    printWin.document.open();
    printWin.document.write(htmlDoc);
    printWin.document.close();
    if (autoPrint) {
      setTimeout(() => {
        printWin.focus();
        printWin.print();
      }, 350);
    }
  } else {
    window.print();
  }
};

const imprimirEscalaPublicada = () => {
  gerarDocumentoImpressaoPdf(true);
};

const exportarPdfEscalaPublicada = () => {
  gerarDocumentoImpressaoPdf(true);
};

onMounted(async () => {
  await carregarOpcoes();
  await consultarEscalas();
});
</script>


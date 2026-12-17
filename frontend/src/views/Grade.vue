<template>
  <div class="grade-container space-y-6">
    <!-- Success Toast Notification -->
    <transition
      enter-active-class="transform ease-out duration-300 transition"
      enter-from-class="translate-y-2 opacity-0 sm:translate-y-0 sm:translate-x-2"
      enter-to-class="translate-y-0 opacity-100 sm:translate-x-0"
      leave-active-class="transition ease-in duration-100"
      leave-from-class="opacity-100"
      leave-to-class="opacity-0"
    >
      <div 
        v-if="toastMessage" 
        class="fixed top-5 right-5 z-50 flex items-center gap-3 text-white px-4 py-3 rounded-xl shadow-xl font-medium text-sm border max-w-xl"
        :class="toastType === 'warning' ? 'bg-amber-600 border-amber-500' : 'bg-emerald-600 border-emerald-500'"
      >
        <span class="text-base shrink-0">{{ toastType === 'warning' ? '⚠️' : '✅' }}</span>
        <span>{{ toastMessage }}</span>
        <button type="button" @click="toastMessage = ''" class="ml-2 hover:opacity-80 text-white font-bold p-1 cursor-pointer shrink-0">
          &times;
        </button>
      </div>
    </transition>

    <!-- Top Header -->
    <div class="flex flex-col xl:flex-row xl:items-center justify-between gap-3 bg-white px-4 py-3.5 rounded-xl shadow-sm border border-gray-200">
      <div class="min-w-0">
        <div class="flex items-center gap-2.5">
          <div class="p-2 bg-paper-primary/10 text-paper-primary rounded-lg shrink-0">
            <CalendarDaysIcon class="h-5 w-5" />
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2 flex-nowrap">
              <h2 class="text-base sm:text-lg font-bold text-paper-sidebar tracking-tight whitespace-nowrap">Gerenciamento de Escala</h2>
              <span 
                v-if="userScope"
                class="px-2 py-0.5 rounded-full text-[10.5px] font-bold border inline-flex items-center gap-1 shadow-2xs whitespace-nowrap shrink-0"
                :class="{
                  'bg-purple-100 text-purple-900 border-purple-300': authStore.isSystemAdmin,
                  'bg-emerald-100 text-emerald-900 border-emerald-300': !authStore.isSystemAdmin && (authStore.isDivgp || userScope.nivel === 'DIVGP_ADMIN'),
                  'bg-blue-100 text-blue-900 border-blue-300': !authStore.isSystemAdmin && !authStore.isDivgp && (userScope.nivel === 'UORG' || userScope.nivel === 'UNIDADE' || userScope.nivel === 'SETOR'),
                  'bg-amber-100 text-amber-900 border-amber-300': !authStore.isSystemAdmin && !authStore.isDivgp && userScope.nivel === 'POSTO',
                  'bg-gray-100 text-gray-700 border-gray-300': !authStore.isSystemAdmin && !authStore.isDivgp && userScope.nivel === 'COLABORADOR'
                }"
                :title="userScope.descricao_escopo"
              >
                <span v-if="authStore.isSystemAdmin">🛡️ Administrador do Sistema</span>
                <span v-else-if="authStore.isDivgp || userScope.nivel === 'DIVGP_ADMIN'">🏢 Gerente da DIVGP</span>
                <span v-else-if="userScope.nivel === 'UORG' || userScope.nivel === 'UNIDADE' || userScope.nivel === 'SETOR'">🏛️ Chefe de Unidade</span>
                <span v-else-if="userScope.nivel === 'POSTO'">📋 Supervisor de Posto</span>
                <span v-else>👤 Colaborador</span>
              </span>
            </div>
            <p class="text-[11px] text-paper-text truncate">Hospital das Clínicas / UFPE · Escala Mensal dos Colaboradores</p>
          </div>
        </div>
      </div>

      <!-- Action & Month/Year selector -->
      <div class="flex flex-wrap items-center gap-2">
        <!-- Month and Year Selection -->
        <div class="flex items-center gap-1.5 bg-gray-50 border border-gray-200 rounded-lg p-1">
          <select 
            v-model="selectedMes" 
            @change="fetchData" 
            class="bg-white border-0 text-xs font-semibold text-paper-sidebar rounded px-2 py-1 focus:ring-1 focus:ring-paper-primary shadow-xs cursor-pointer"
          >
            <option v-for="(nome, idx) in mesesNomes" :key="idx + 1" :value="idx + 1">
              {{ nome }}
            </option>
          </select>

          <select 
            v-model="selectedAno" 
            @change="fetchData" 
            class="bg-white border-0 text-xs font-semibold text-paper-sidebar rounded px-2 py-1 focus:ring-1 focus:ring-paper-primary shadow-xs cursor-pointer"
          >
            <option v-for="ano in anosDisponiveis" :key="ano" :value="ano">
              {{ ano }}
            </option>
          </select>
        </div>

        <!-- Seletor de Modo de Visualização (Tabela / Calendário) -->
        <div class="inline-flex rounded-lg bg-gray-100 p-0.5 border border-gray-300 shadow-xs">
          <button 
            type="button" 
            @click="viewMode = 'tabela'"
            class="flex items-center gap-1 px-2.5 py-1 text-[11px] font-bold rounded-md transition-all cursor-pointer whitespace-nowrap"
            :class="viewMode === 'tabela' 
              ? 'bg-white text-paper-primary shadow-xs border border-gray-200' 
              : 'text-gray-600 hover:text-gray-950 hover:bg-gray-200/50'"
            title="Exibir no formato tradicional de grade matricial mensal"
          >
            <TableCellsIcon class="h-3.5 w-3.5 text-paper-primary" />
            <span>Tabela</span>
          </button>

          <button 
            type="button" 
            @click="viewMode = 'calendario'"
            class="flex items-center gap-1 px-2.5 py-1 text-[11px] font-bold rounded-md transition-all cursor-pointer whitespace-nowrap"
            :class="viewMode === 'calendario' 
              ? 'bg-white text-paper-primary shadow-xs border border-gray-200' 
              : 'text-gray-600 hover:text-gray-950 hover:bg-gray-200/50'"
            title="Exibir no formato de calendário mensal com profissionais alocados por dia"
          >
            <CalendarIcon class="h-3.5 w-3.5 text-paper-primary" />
            <span>Calendário</span>
          </button>
        </div>

        <!-- Action Buttons -->
        <button 
          type="button"
          @click="imprimirEscalaSelecionada()" 
          :disabled="sortedMatrixData.length === 0"
          class="inline-flex items-center gap-1.5 bg-white hover:bg-gray-50 text-paper-sidebar border border-gray-300 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all shadow-xs hover:border-gray-400 cursor-pointer whitespace-nowrap disabled:opacity-50 disabled:cursor-not-allowed"
          title="Imprimir ou salvar em PDF a escala exibida conforme os filtros selecionados (A4 Paisagem)"
        >
          <PrinterIcon class="h-3.5 w-3.5 text-paper-primary" />
          <span>Imprimir Escala</span>
        </button>

        <button 
          @click="openCopiarModal" 
          class="inline-flex items-center gap-1.5 bg-white hover:bg-gray-50 text-paper-sidebar border border-gray-300 px-2.5 py-1.5 rounded-lg text-xs font-medium transition-all shadow-xs hover:border-gray-400 cursor-pointer whitespace-nowrap"
        >
          <DocumentDuplicateIcon class="h-3.5 w-3.5 text-paper-primary" />
          <span>Copiar Escala</span>
        </button>

        <button 
          @click="openCriarModal" 
          class="inline-flex items-center gap-1.5 bg-paper-primary hover:bg-paper-primary-hover text-white px-3 py-1.5 rounded-lg text-xs font-medium transition-all shadow-sm active:scale-98 cursor-pointer whitespace-nowrap"
        >
          <PlusIcon class="h-3.5 w-3.5" />
          <span>Nova Escala</span>
        </button>
      </div>
    </div>

    <!-- Summary KPI Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <!-- Total Colaboradores -->
      <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-200 hover:border-paper-primary/40 transition-all">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-xs font-semibold text-paper-text uppercase tracking-wider">Colaboradores no Setor</p>
            <p class="text-3xl font-extrabold text-paper-sidebar mt-1">{{ indicators.total_colaboradores }}</p>
            <p class="text-xs text-gray-500 mt-1">Lotação ativa nesta unidade</p>
          </div>
          <div class="p-3 bg-blue-50 text-paper-primary rounded-xl">
            <UserGroupIcon class="h-6 w-6" />
          </div>
        </div>
      </div>

      <!-- Férias/Afastados no Mês -->
      <div 
        @click="openCentralFeriasModal()"
        class="bg-white p-5 rounded-xl shadow-sm border border-gray-200 hover:border-amber-400 transition-all cursor-pointer"
        title="Clique para abrir a Fonte Única de Férias e verificar o reflexo nas escalas"
      >
        <div class="flex items-center justify-between">
          <div>
            <p class="text-xs font-semibold text-paper-text uppercase tracking-wider">Férias</p>
            <p class="text-3xl font-extrabold text-amber-700 mt-1">{{ indicators.total_ferias }}</p>
            <p class="text-xs text-gray-500 mt-1">Refletidas automaticamente na escala</p>
          </div>
          <div class="p-3 bg-amber-50 text-amber-600 rounded-xl">
            <SunIcon class="h-6 w-6" />
          </div>
        </div>
      </div>

      <!-- Múltiplas Lotações -->
      <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-200 hover:border-purple-300 transition-all">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-xs font-semibold text-paper-text uppercase tracking-wider">Múltiplas Lotações</p>
            <p class="text-3xl font-extrabold text-purple-800 mt-1">{{ indicators.total_multiplas_lotacoes }}</p>
            <p class="text-xs text-gray-500 mt-1">Alocados em mais de um posto</p>
          </div>
          <div class="p-3 bg-purple-50 text-purple-600 rounded-xl">
            <ArrowsRightLeftIcon class="h-6 w-6" />
          </div>
        </div>
      </div>

      <!-- Inconsistências / Alerta de Carga Horária -->
      <div 
        class="bg-white p-5 rounded-xl shadow-sm border transition-all"
        :class="(indicators.total_inconsistencias || 0) > 0 ? (isPostoScopedManager ? 'border-amber-300 bg-amber-50/40 hover:border-amber-400' : 'border-rose-300 bg-rose-50/30 hover:border-rose-400') : 'border-gray-200 hover:border-emerald-300'"
      >
        <div class="flex items-center justify-between">
          <div>
            <p class="text-xs font-semibold text-paper-text uppercase tracking-wider">
              {{ isPostoScopedManager ? 'Alerta: Divergência de CH' : 'Inconsistências (CH)' }}
            </p>
            <p class="text-3xl font-extrabold mt-1" :class="(indicators.total_inconsistencias || 0) > 0 ? (isPostoScopedManager ? 'text-amber-700' : 'text-rose-700') : 'text-emerald-700'">
              {{ indicators.total_inconsistencias || 0 }}
            </p>
            <p class="text-xs text-gray-500 mt-1">
              {{ (indicators.total_inconsistencias || 0) > 0 ? (isPostoScopedManager ? 'Divergência de carga horária (informativo no posto)' : 'Divergência calculada × informada') : 'Escalas compatíveis com a carga informada' }}
            </p>
          </div>
          <div class="p-3 rounded-xl" :class="(indicators.total_inconsistencias || 0) > 0 ? (isPostoScopedManager ? 'bg-amber-100 text-amber-700' : 'bg-rose-100 text-rose-600') : 'bg-emerald-50 text-emerald-600'">
            <CheckCircleIcon class="h-6 w-6" />
          </div>
        </div>
      </div>
    </div>

    <!-- Filters Section -->
    <div class="bg-white p-4 rounded-xl shadow-sm border border-gray-200 flex flex-wrap gap-4 items-end">
      <!-- Unidade Filter (Filtered by permission & Hierarchy) -->
      <div class="space-y-1 w-full sm:w-80">
        <div class="flex items-center justify-between">
          <label class="block text-xs font-semibold text-paper-text uppercase flex items-center gap-1">
            <span>Órgão / Unidade</span>
            <span v-if="!authStore.isAdmin && isSingleUnitScopedManager" class="text-[10px] text-emerald-700 font-semibold">(Sua Unidade)</span>
            <span v-else-if="!authStore.isAdmin" class="text-[10px] text-gray-400 font-normal">(Permitidas)</span>
          </label>
          <label v-if="selectedUnidadeId && (authStore.isAdmin || unidadesDisponiveis.length > 1)" class="inline-flex items-center gap-1 text-[11px] font-semibold text-paper-primary cursor-pointer hover:underline select-none">
            <input 
              type="checkbox" 
              v-model="incluirSubordinadas" 
              @change="onUnidadeChange"
              class="rounded text-paper-primary focus:ring-paper-primary h-3.5 w-3.5 border-gray-300 cursor-pointer"
            />
            <span>Hierarquia (Subordinadas)</span>
          </label>
        </div>
        <select 
          v-model="selectedUnidadeId" 
          @change="onUnidadeChange" 
          :disabled="isSingleUnitScopedManager"
          class="form-control text-sm w-full font-medium disabled:bg-gray-100 disabled:text-gray-700 disabled:cursor-not-allowed"
        >
          <option v-if="authStore.isAdmin || unidadesDisponiveis.length > 1" :value="undefined">Todas as Unidades Autorizadas</option>
          <option v-for="u in unidadesFormatadasHierarquia" :key="u.id" :value="u.id">
            {{ u.display_nome }}
          </option>
        </select>
      </div>

      <!-- Categoria / Cargo Filter -->
      <div class="space-y-1 w-full sm:w-48">
        <label class="block text-xs font-semibold text-paper-text uppercase">Categoria</label>
        <select 
          v-model="selectedCargoId" 
          @change="fetchData" 
          class="form-control text-sm w-full font-medium"
        >
          <option :value="undefined">Todas as Categorias</option>
          <option v-for="c in sortedCargos" :key="c.id" :value="c.id">
            {{ c.nome }}
          </option>
        </select>
      </div>

      <!-- Posto de Serviço Filter -->
      <div class="space-y-1 w-full sm:w-48 notranslate" translate="no">
        <label class="block text-xs font-semibold text-paper-text uppercase notranslate flex items-center gap-1" translate="no">
          <span>Posto de Serviço</span>
          <span v-if="isSinglePostoScopedManager" class="text-[10px] text-emerald-700 font-semibold">(Seu Posto)</span>
          <span v-else-if="isPostoScopedManager" class="text-[10px] text-amber-700 font-semibold">(Seus Postos)</span>
        </label>
        <select 
          v-model="selectedPostoId" 
          @change="onPostoChange" 
          :disabled="isSinglePostoScopedManager"
          class="form-control text-sm w-full font-medium notranslate disabled:bg-gray-100 disabled:text-gray-700 disabled:cursor-not-allowed"
          translate="no"
        >
          <option v-if="!isSinglePostoScopedManager" :value="undefined">
            {{ isPostoScopedManager ? 'Todos os Meus Postos' : 'Todos os Postos' }}
          </option>
          <option v-for="p in postosFiltrados" :key="p.id" :value="p.id">
            {{ p.nome }}
          </option>
        </select>
      </div>

      <!-- Status Filter (DIVGP) -->
      <div class="space-y-1 w-full sm:w-64">
        <label class="block text-xs font-semibold text-paper-text uppercase flex items-center justify-between">
          <span>Status da Escala</span>
         
        </label>
        <select 
          v-model="selectedStatus" 
          @change="fetchData" 
          class="form-control text-sm w-full font-medium"
        >
          <option value="Todos">Todos os Status</option>
          <option value="Rascunho">⚪ Em elaboração — Escala sendo preenchida pelo supervisor</option>
          <option value="Enviada_Superior">🔵 Aguardando revisão — Enviada à chefia da unidade</option>
          <option value="Em_Revisao">🟣 Em revisão — Chefia da unidade está revisando</option>
          <option value="Aguardando_DIVGP">🔷 Aguardando DIVGP — Lote encaminhado à DIVGP</option>
          <option value="Em_Analise_DIVGP">💠 Em análise DIVGP — DIVGP está analisando</option>
          <option value="Devolvida">🟠 Devolvida para correção — Necessita ajuste</option>
          <option value="Aprovada">🟡 Aprovada — Aprovada para publicação</option>
          <option value="DIVGP_PUBLICADAS">🟢 Publicada — Escala disponibilizada para consulta</option>
          <option value="Pendente">🔴 Sem Escala Cadastrada</option>
        </select>
      </div>

      <!-- Search Input -->
      <div class="space-y-1 flex-1 min-w-[200px]">
        <label class="block text-xs font-semibold text-paper-text uppercase">Buscar Colaborador</label>
        <div class="relative">
          <input 
            v-model="searchTerm" 
            @input="onSearchInput" 
            type="text" 
            placeholder="Nome ou SIAPE/Matrícula..." 
            class="form-control text-sm w-full pr-8"
          />
          <span v-if="searchTerm" @click="clearSearch" class="absolute right-2.5 top-2.5 text-gray-400 hover:text-gray-600 cursor-pointer text-xs">
            ✕
          </span>
        </div>
      </div>

      <!-- Clear Filters Button -->
      <button 
        @click="clearFilters" 
        class="bg-white border border-gray-300 text-paper-text px-4 py-2 rounded-lg text-sm hover:bg-gray-50 transition-colors shadow-xs cursor-pointer"
      >
        Limpar Filtros
      </button>
    </div>

    <!-- Monthly Grid Matrix Table -->
    <div v-if="viewMode === 'tabela'" class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <div class="bg-paper-sidebar text-white px-5 py-3.5 flex flex-wrap justify-between items-center gap-3">
        <div class="flex items-center gap-2 flex-wrap">
          <h3 class="font-semibold text-sm">
            {{ getUnidadeNomeDisplay() }} · {{ mesesNomes[selectedMes - 1] }} / {{ selectedAno }}
          </h3>
          <span class="text-xs bg-blue-500/30 text-blue-100 px-2 py-0.5 rounded-full">
            {{ matrixData.length }} colaborador(es)
          </span>

          <!-- Identificação da Unidade Publicada -->
          <span 
            v-if="selectedUnidadeId && hasGradesPublicadasNaUnidade" 
            class="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-bold bg-emerald-400 text-emerald-950 shadow-xs"
            title="Unidade com escalas publicadas para consulta"
          >
            <span>🟢 Unidade Publicada</span>
          </span>

          <!-- Chips com os Filtros Selecionados Atualmente -->
          <div v-if="activeFiltersList.length > 0" class="flex items-center gap-1.5 flex-wrap">
            <span 
              v-for="(f, fIdx) in activeFiltersList" 
              :key="fIdx"
              class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-white/15 text-white border border-white/20 shadow-2xs"
            >
              <span class="text-blue-200 text-[10px] font-bold uppercase tracking-wider">{{ f.label }}:</span>
              <span class="font-semibold text-amber-300">{{ f.value }}</span>
            </span>
          </div>

          <!-- Botões de ordenação rápida -->
          <div class="flex items-center gap-1.5 flex-wrap">
            <button 
              @click="toggleSort('dias_alocados')" 
              class="text-xs px-2.5 py-1 rounded-md font-medium transition-all flex items-center gap-1 cursor-pointer border"
              :class="sortColumn === 'dias_alocados' ? 'bg-amber-400 text-gray-900 border-amber-300 shadow-xs font-semibold' : 'bg-white/10 hover:bg-white/20 text-white border-white/20'"
              title="Ordenar a grade colocando no topo os colaboradores que possuem escalas/plantões alocados"
            >
              <span>📅 Dias Alocados</span>
              <span class="font-mono text-[11px]">{{ sortColumn === 'dias_alocados' ? (sortDirection === 'desc' ? '▼' : '▲') : '↕' }}</span>
            </button>
            <button 
              @click="toggleSort('cargo')" 
              class="text-xs px-2.5 py-1 rounded-md font-medium transition-all flex items-center gap-1 cursor-pointer border"
              :class="sortColumn === 'cargo' ? 'bg-amber-400 text-gray-900 border-amber-300 shadow-xs font-semibold' : 'bg-white/10 hover:bg-white/20 text-white border-white/20'"
              title="Ordenar alfabeticamente por Cargo do colaborador"
            >
              <span>🏷️ Cargo</span>
              <span class="font-mono text-[11px]">{{ sortColumn === 'cargo' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</span>
            </button>
            <button 
              @click="toggleSort('escala')" 
              class="text-xs px-2.5 py-1 rounded-md font-medium transition-all flex items-center gap-1 cursor-pointer border"
              :class="sortColumn === 'escala' ? 'bg-amber-400 text-gray-900 border-amber-300 shadow-xs font-semibold' : 'bg-white/10 hover:bg-white/20 text-white border-white/20'"
              title="Ordenar pela Escala de trabalho do cadastro do colaborador"
            >
              <span>⏱️ Escala</span>
              <span class="font-mono text-[11px]">{{ sortColumn === 'escala' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</span>
            </button>
          </div>

          <!-- Indicador de Dia Selecionado / Destaque -->
          <div 
            v-if="selectedDiaHighlight" 
            class="flex items-center gap-1.5 bg-amber-400 text-gray-950 px-2.5 py-1 rounded-md text-xs font-bold shadow-xs animate-fade-in"
          >
            <span>Dia {{ selectedDiaHighlight }} selecionado</span>
            <button 
              @click="selectedDiaHighlight = null" 
              class="hover:bg-amber-500 rounded p-0.5 transition-colors cursor-pointer"
              title="Limpar destaque do dia"
            >
              <XMarkIcon class="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
        <div class="flex items-center gap-2 flex-wrap">
          <!-- Ação em lote 1: Enviar para Revisão da Chefia da Unidade (apenas quando a unidade possui Postos de Serviço e o usuário não é a Chefia da Unidade) -->
          <button 
            v-if="precisaEnviarParaRevisao"
            @click="enviarLoteSuperior" 
            class="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center gap-1.5 cursor-pointer"
            title="Controle de envio por lote ao Chefe da Unidade (Status: Aguardando revisão)."
          >
            <ArrowUpCircleIcon class="h-4 w-4" />
            <span>Enviar Lote p/ Revisão</span>
          </button>

          <!-- Ação em lote 2: Encaminhar Lote à DIVGP (Chefia da Unidade ou Admin do Sistema — oculto para perfil DIVGP) -->
          <button 
            v-if="!isDivgpOnlyProfile && matrixData.length > 0 && ((selectedUnidadeId && isTopLevelForSelectedUnit) || authStore.isAdmin)"
            @click="enviarLoteDivgpUnidade" 
            class="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center gap-1.5 cursor-pointer"
            title="Encaminhar à DIVGP o lote filtrado na consulta atual (Status: Aguardando DIVGP)."
          >
            <ArrowUpCircleIcon class="h-4 w-4" />
            <span>Encaminhar Lote à DIVGP</span>
          </button>

          <!-- Ação em lote DIVGP: Devolver Lote para Unidade Revisar (obedece aos filtros ativos) -->
          <button 
            v-if="matrixData.length > 0 && authStore.isAdmin"
            @click="openDevolverLoteModal" 
            class="px-3 py-1.5 bg-rose-600 hover:bg-rose-500 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center gap-1.5 cursor-pointer"
            title="Devolver à unidade de origem para revisão as escalas filtradas em avaliação na DIVGP (Status: Devolvida para correção)."
          >
            <ArrowUturnLeftIcon class="h-4 w-4" />
            <span>Devolver p/ Unidade Revisar</span>
            <span v-if="gradesElegiveisDevolucaoDivgp.length > 0" class="px-1.5 py-0.2 rounded bg-rose-800/80 text-[10px] font-extrabold">
              {{ gradesElegiveisDevolucaoDivgp.length }}
            </span>
          </button>

          <!-- Ação em lote 3: Publicar Lote (DIVGP / Admin — obedece aos filtros ativos) -->
          <button 
            v-if="matrixData.length > 0 && authStore.isAdmin"
            @click="publishAllUnidade" 
            class="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-lg text-xs font-bold transition-all shadow-xs flex items-center gap-1.5 cursor-pointer"
            title="Publicar para consulta o lote filtrado na tela atual (Status: Publicada)."
          >
            <MegaphoneIcon class="h-4 w-4" />
            <span>Publicar Lote (DIVGP)</span>
          </button>

          <!-- Botão Histórico de Movimentações do Lote da Unidade -->
          <button 
            v-if="selectedUnidadeId"
            @click="openHistoricoLoteModal" 
            class="px-2.5 py-1.5 bg-white/15 hover:bg-white/25 text-white border border-white/25 rounded-lg text-xs font-bold transition-all shadow-xs flex items-center gap-1.5 cursor-pointer"
            title="Consultar histórico de envios, revisões, aprovações e devoluções do lote desta unidade"
          >
            <ClockIcon class="h-4 w-4 text-amber-300" />
            <span>Histórico do Lote</span>
          </button>
          <div class="hidden md:flex items-center gap-2.5 text-xs text-blue-200 border-l border-blue-400/30 pl-3">
            <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-blue-100 border border-blue-300 inline-block"></span> M</span>
            <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-amber-100 border border-amber-300 inline-block"></span> T</span>
            <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-purple-100 border border-purple-300 inline-block"></span> N</span>
            <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-emerald-100 border border-emerald-300 inline-block"></span> D</span>
            <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-rose-100 border border-rose-300 inline-block"></span> FE</span>
          </div>
        </div>
      </div>

      <!-- Barra de Rolagem Horizontal Superior Sincronizada -->
      <div 
        ref="topScrollContainer" 
        @scroll="handleTopScroll"
        class="overflow-x-auto border-b border-gray-200 bg-gray-50/70 scrollbar-thin"
        style="height: 14px;"
      >
        <div :style="{ width: tableScrollWidth + 'px', height: '1px' }"></div>
      </div>

      <!-- Table Content -->
      <div 
        ref="bottomScrollContainer" 
        @scroll="handleBottomScroll" 
        class="overflow-x-auto scrollbar-thin"
      >
        <table ref="matrixTableRef" class="w-full text-xs text-left border-collapse">
          <thead class="bg-gray-100 text-paper-text uppercase font-semibold text-[11px] select-none">
            <tr>
              <th 
                class="px-2.5 py-2.5 sticky left-0 bg-gray-100 z-20 border-b border-r border-gray-200 w-[420px] min-w-[420px] max-w-[420px] transition-colors"
              >
                <div 
                  @click="toggleSort('nome')" 
                  class="cursor-pointer hover:text-paper-primary flex items-center gap-1 font-bold text-[10.5px]"
                  title="Clique para ordenar por Nome do Profissional"
                >
                  <span>Profissional (Siape - Nome - Cargo)</span>
                  <span class="text-xs font-mono text-gray-500">{{ sortColumn === 'nome' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</span>
                </div>
              </th>
              <th 
                v-for="dia in totalDiasMes" 
                :key="dia" 
                @click="toggleDiaHighlight(dia)"
                class="px-1 py-2 text-center border-b border-r border-gray-200 min-w-[32px] max-w-[34px] relative select-none cursor-pointer hover:bg-amber-100/70 transition-colors"
                :class="[
                  selectedDiaHighlight === dia ? 'bg-amber-400 text-gray-900 font-black ring-2 ring-inset ring-amber-500 shadow-sm' :
                  (sortColumn === ('dia_' + dia) ? 'bg-amber-100 text-amber-900 font-black border-b-2 border-b-amber-500' :
                  (feriadosMesMap[dia] ? 'bg-rose-50/90 text-rose-900 font-bold border-b-2 border-b-rose-400' : 
                  (isWeekend(dia) ? 'bg-gray-200/60 font-bold text-gray-800' : '')))
                ]"
                :title="(feriadosMesMap[dia] ? ('Feriado: ' + feriadosMesMap[dia]) : (getDiaSemanaSigla(dia) + ' - Dia ' + dia)) + ' (Clique para destacar colaboradores em escala e ordenar)'"
              >
                <div class="flex items-center justify-center gap-0.5">
                  <span>{{ dia }}</span>
                  <span v-if="feriadosMesMap[dia]" class="w-1.5 h-1.5 rounded-full bg-rose-500 inline-block" title="Feriado Oficial"></span>
                </div>
                <div class="text-[9px] font-normal notranslate" translate="no" :class="[selectedDiaHighlight === dia ? 'text-gray-900 font-bold' : (feriadosMesMap[dia] ? 'text-rose-700 font-bold' : 'text-gray-500')]">
                  {{ feriadosMesMap[dia] ? 'FER' : getDiaSemanaSigla(dia) }}
                </div>
              </th>
              <th 
                @click="toggleSort('ch_informada')"
                class="px-2 py-3 text-center border-b border-r border-gray-200 min-w-[92px] max-w-[105px] cursor-pointer hover:bg-gray-200/80 transition-colors"
                title="Carga Horária mensal informada no cadastro da escala (Clique para ordenar)"
              >
                <div class="flex items-center justify-center gap-1 leading-tight">
                  <span>Carga Horária</span>
                  <span class="text-xs font-mono text-gray-500">{{ sortColumn === 'ch_informada' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</span>
                </div>
              </th>
              <th 
                @click="toggleSort('horas')"
                class="px-2 py-3 text-center border-b border-r border-gray-200 min-w-[100px] max-w-[115px] cursor-pointer hover:bg-gray-200/80 transition-colors"
                title="Soma das horas informadas nos dias da escala (Clique para ordenar)"
              >
                <div class="flex items-center justify-center gap-1 leading-tight">
                  <span>Carga Horária Calculada</span>
                  <span class="text-xs font-mono text-gray-500">{{ sortColumn === 'horas' ? (sortDirection === 'asc' ? '▲' : '▼') : '↕' }}</span>
                </div>
              </th>
              <th class="px-2.5 py-3 text-center border-b border-r border-gray-200 min-w-[110px] max-w-[125px]">
                <span>Status</span>
              </th>
              <th class="px-3 py-3 text-center border-b border-gray-200 min-w-[70px]">Ações</th>
            </tr>
          </thead>

          <tbody class="divide-y divide-gray-100">
            <!-- Loading State -->
            <tr v-if="loading">
              <td :colspan="totalDiasMes + 5" class="px-4 py-12 text-center text-gray-500">
                <div class="flex flex-col items-center justify-center gap-2">
                  <div class="w-8 h-8 border-4 border-paper-primary border-t-transparent rounded-full animate-spin"></div>
                  <span>Carregando dados da escala...</span>
                </div>
              </td>
            </tr>

            <!-- Empty State -->
            <tr v-else-if="sortedMatrixData.length === 0">
              <td :colspan="totalDiasMes + 5" class="px-4 py-12 text-center text-gray-500">
                <p class="font-medium text-gray-700">Nenhum colaborador encontrado para os filtros selecionados.</p>
                <p class="text-xs text-gray-400 mt-1">Tente ajustar a unidade, a categoria ou o termo de busca.</p>
              </td>
            </tr>

            <!-- Data Rows -->
            <tr 
              v-else 
              v-for="row in sortedMatrixData" 
              :key="row.funcionario_id" 
              class="transition-colors group"
              :class="[
                selectedDiaHighlight && hasPlantaoNoDia(row, selectedDiaHighlight)
                  ? 'bg-amber-50/80 hover:bg-amber-100/70'
                  : (selectedDiaHighlight
                      ? 'opacity-60 hover:opacity-100 hover:bg-blue-50/30'
                      : 'hover:bg-blue-50/40')
              ]"
            >
              <!-- Sticky Colaborador Column -->
              <td 
                class="px-2.5 py-2 sticky left-0 font-medium text-paper-sidebar z-10 shadow-[2px_0_4px_rgba(0,0,0,0.04)] border-r border-gray-200 transition-colors w-[420px] min-w-[420px] max-w-[420px]"
                :class="[
                  selectedDiaHighlight && hasPlantaoNoDia(row, selectedDiaHighlight)
                    ? 'bg-amber-50/95 border-l-4 border-l-amber-500 font-semibold'
                    : 'bg-white group-hover:bg-slate-50'
                ]"
              >
                <div class="font-semibold text-gray-900 truncate text-[10px] sm:text-[10.5px] leading-tight" :title="(row.matricula ? row.matricula + ' - ' : '') + row.nome + ((row.cargo && row.cargo !== '-') ? ' (' + row.cargo + ')' : '')">
                  <span>{{ formatProfissional70(row) }}</span>
                </div>
                <!-- Badge funcional da Fonte Única de Férias com datas vigentes e origem oficial -->
                <div v-if="row.is_ferias_mes" class="flex flex-wrap gap-1 mt-0.5">
                  <span 
                    v-if="row.ferias_periodos && row.ferias_periodos.length > 0"
                    v-for="fp in row.ferias_periodos"
                    :key="fp.id"
                    @click.stop="openCentralFeriasModal(row.funcionario_id)"
                    class="px-1.5 py-0.2 rounded text-[8.5px] font-bold bg-rose-100 hover:bg-rose-200 text-rose-800 border border-rose-300 cursor-pointer inline-flex items-center gap-1"
                    :title="`Férias Vigentes (${formatDateBR(fp.data_inicio)} a ${formatDateBR(fp.data_fim)}) · Origem Oficial: ${fp.origem_dados || 'CADASTRO_DIVGP'} · Responsável: ${fp.login || 'DIVGP'}${authStore.isAdmin ? ' (Clique para gerenciar na Central de Férias DIVGP)' : ''}`"
                  >
                    <span>🏖️ Férias: {{ formatDateBR(fp.data_inicio).slice(0, 5) }} a {{ formatDateBR(fp.data_fim).slice(0, 5) }}</span>
                  </span>
                  <span 
                    v-else
                    @click.stop="openCentralFeriasModal(row.funcionario_id)"
                    class="px-1.5 py-0.2 rounded text-[8.5px] font-semibold bg-rose-100 text-rose-700 border border-rose-200 cursor-pointer"
                  >
                    🏖️ Férias
                  </span>
                </div>
              </td>

              <!-- Days Columns -->
              <td 
                v-for="diaItem in row.dias" 
                :key="diaItem.dia" 
                class="px-0.5 py-1.5 text-center border-r border-gray-100"
                :class="[
                  selectedDiaHighlight === diaItem.dia && hasPlantaoNoDia(row, diaItem.dia)
                    ? 'bg-amber-100/90 ring-1 ring-inset ring-amber-400'
                    : (selectedDiaHighlight === diaItem.dia
                        ? 'bg-amber-50/40'
                        : (feriadosMesMap[diaItem.dia] ? 'bg-rose-50/40' : 
                           (isWeekend(diaItem.dia) ? 'bg-gray-50/70 group-hover:bg-blue-50/30' : '')))
                ]"
              >
                <!-- Quando há turno na unidade/posto atual E/OU 1 ou mais alocações em outros locais no mesmo dia -->
                <div 
                  v-if="diaItem.sigla || (diaItem.outras_alocacoes && diaItem.outras_alocacoes.length > 0) || diaItem.is_outra_unidade"
                  class="flex flex-col items-center justify-center gap-0.5"
                >
                  <!-- Badge do turno na unidade/posto atual -->
                  <span 
                    v-if="diaItem.sigla" 
                    :class="[
                      getSiglaBadgeClass(diaItem.sigla),
                      diaItem.sigla.length > 3 ? 'px-1 min-w-[24px] text-[8.5px]' : 'w-6 text-[10px]'
                    ]"
                    class="inline-block py-0.5 rounded font-bold shadow-xs cursor-default"
                    :title="getDiaTooltip(diaItem)"
                  >
                    {{ diaItem.sigla }}
                  </span>

                  <!-- Badges de TODAS as outras alocações do colaborador neste mesmo dia (múltiplos locais/postos) -->
                  <template v-if="diaItem.outras_alocacoes && diaItem.outras_alocacoes.length > 0">
                    <span 
                      v-for="(outraAloc, oIdx) in diaItem.outras_alocacoes" 
                      :key="oIdx"
                      class="inline-flex items-center justify-center min-w-[24px] px-0.5 py-0.2 rounded text-[8.5px] font-bold bg-teal-50 text-teal-800 border border-dashed border-teal-400 cursor-help leading-tight"
                      :title="`Alocado em ${outraAloc.unidade_nome}: ${outraAloc.sigla}${outraAloc.horas ? ' (' + outraAloc.horas + 'h)' : ''}${diaItem.todas_alocacoes_dia && diaItem.todas_alocacoes_dia.length > 1 ? ' · ' + getDiaTooltip(diaItem) : ''}`"
                    >
                      {{ outraAloc.sigla }}
                    </span>
                  </template>
                  <!-- Fallback compatibilidade caso outras_alocacoes não venha preenchido -->
                  <span 
                    v-else-if="diaItem.is_outra_unidade && diaItem.outra_unidade_sigla" 
                    class="inline-flex items-center justify-center w-6 py-0.5 rounded text-[9px] font-bold bg-teal-50 text-teal-700 border border-dashed border-teal-400 cursor-help"
                    :title="diaItem.descricao || ('Escala em outra unidade: ' + diaItem.outra_unidade_nome)"
                  >
                    {{ diaItem.outra_unidade_sigla }}
                  </span>
                </div>
                <span v-else-if="diaItem.is_ferias" class="inline-block w-6 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-700">
                  FE
                </span>
                <!-- Feriado Oficial sem turno -->
                <span 
                  v-else-if="diaItem.is_feriado" 
                  class="inline-flex items-center justify-center w-6 py-0.5 rounded text-[9px] font-bold bg-rose-50 text-rose-700 border border-rose-200 cursor-help"
                  :title="'Feriado: ' + (diaItem.feriado_nome || 'Feriado Oficial')"
                >
                  FR
                </span>
                <span v-else class="text-gray-300 font-light select-none">-</span>
              </td>

              <!-- Carga Horária (Informada no Cadastro) Column -->
              <td 
                class="px-2 py-2 text-center border-r border-gray-200 whitespace-nowrap select-none transition-colors"
                :class="selectedDiaHighlight && hasPlantaoNoDia(row, selectedDiaHighlight) ? 'bg-amber-100/50' : 'bg-white/60'"
                :title="row.carga_horaria_informada !== null && row.carga_horaria_informada !== undefined ? `Carga horária mensal informada no cadastro da escala: ${row.carga_horaria_informada}h` : 'Carga horária mensal ainda não informada no cadastro da escala'"
              >
                <span
                  v-if="row.carga_horaria_informada !== null && row.carga_horaria_informada !== undefined"
                  class="text-[11px] font-extrabold font-mono text-paper-sidebar"
                >
                  {{ row.carga_horaria_informada }}h
                </span>
                <span v-else class="text-[11px] text-gray-400 font-mono">—</span>
              </td>

              <!-- Carga Horária Calculada (Soma dos dias informados) Column -->
              <td 
                class="px-2 py-2 text-center border-r border-gray-200 whitespace-nowrap select-none transition-colors"
                :class="selectedDiaHighlight && hasPlantaoNoDia(row, selectedDiaHighlight) ? 'bg-amber-100/50' : 'bg-gray-50/40'"
                :title="`Soma das horas informadas nos dias da escala: ${row.total_horas_escaladas || 0}h`"
              >
                <span class="text-[11px] font-extrabold font-mono tracking-tight text-paper-sidebar">
                  {{ row.total_horas_escaladas || 0 }}h
                </span>
              </td>

              <!-- Status da Escala Column (Após Carga Horária) -->
              <td 
                class="px-2 py-2 text-center border-r border-gray-200 whitespace-nowrap select-none transition-colors"
                :class="selectedDiaHighlight && hasPlantaoNoDia(row, selectedDiaHighlight) ? 'bg-amber-100/50' : ''"
              >
                <div class="flex flex-col items-center justify-center gap-0.5">
                  <span 
                    v-if="row.grade_id && row.grade_status !== 'Pendente'"
                    class="px-2 py-0.5 rounded text-[9.5px] font-bold border inline-flex items-center gap-1 shadow-2xs"
                    :class="getStatusBadgeClass(row.grade_status)"
                    :title="getRastreabilidadeTooltip(row)"
                  >
                    <span>{{ getStatusDisplayLabel(row.grade_status) }}</span>
                  </span>
                  <span v-else class="text-[9.5px] text-gray-400 italic">
                    Sem Escala
                  </span>

                  <!-- Resumo de Rastreabilidade (Quem enviou / revisou / aprovou / devolveu) -->
                  <span 
                    v-if="row.grade_id && ['Devolvida', 'Devolvida_Correcao'].includes(row.grade_status) && (row.justificativa_devolucao || row.devolvido_por)"
                    class="text-[8.5px] text-rose-700 font-semibold max-w-[130px] truncate"
                    :title="`Devolvida por ${row.devolvido_por || '-'}${row.data_devolucao ? ' em ' + formatDateTimeBR(row.data_devolucao) : ''}: ${row.justificativa_devolucao || row.observacao || ''}`"
                  >
                    ↩ {{ row.devolvido_por || 'Devolvida' }}{{ row.justificativa_devolucao ? ': ' + row.justificativa_devolucao : '' }}
                  </span>
                  <span 
                    v-else-if="row.grade_id && (row.aprovado_por || row.publicado_por)"
                    class="text-[8.5px] text-emerald-700 font-medium max-w-[130px] truncate"
                    :title="getRastreabilidadeTooltip(row)"
                  >
                    ✓ Apr: {{ row.aprovado_por || row.publicado_por }}
                  </span>
                  <span 
                    v-else-if="row.grade_id && row.revisado_por"
                    class="text-[8.5px] text-purple-700 font-medium max-w-[130px] truncate"
                    :title="getRastreabilidadeTooltip(row)"
                  >
                    👁 Rev: {{ row.revisado_por }}
                  </span>
                  <span 
                    v-else-if="row.grade_id && row.enviado_por"
                    class="text-[8.5px] text-blue-700 font-medium max-w-[130px] truncate"
                    :title="getRastreabilidadeTooltip(row)"
                  >
                    📤 Env: {{ row.enviado_por }}
                  </span>
                </div>
              </td>

              <!-- Actions column -->
              <td class="px-2 py-2 text-center border-gray-200 space-x-1 whitespace-nowrap">
                <!-- Etapa 1 -> 2: Envio individual oculto para Supervisor de Posto (POSTO envia exclusivamente via Lote p/ Revisão) -->
                <button 
                  v-if="row.grade_id && ['Rascunho', 'Em_Elaboracao', 'Devolvida', 'Devolvida_Correcao'].includes(row.grade_status) && precisaEnviarParaRevisao && !isPostoScopedManager" 
                  @click="enviarSuperiorSingleGrade(row.grade_id)" 
                  class="p-1 text-blue-600 hover:bg-blue-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Enviar para Revisão (Enviada à chefia da unidade — Status: Aguardando revisão)"
                >
                  <ArrowUpCircleIcon class="h-4 w-4" />
                </button>

                <!-- Etapa 2 -> 3: Chefia da unidade inicia revisão (Em revisão) -->
                <button 
                  v-if="row.grade_id && ['Enviada_Superior', 'Enviada', 'Aguardando_Revisao'].includes(row.grade_status) && !isDivgpOnlyProfile && (isTopLevelForSelectedUnit || authStore.isAdmin)" 
                  @click="iniciarRevisaoSingleGrade(row.grade_id)" 
                  class="p-1 text-purple-600 hover:bg-purple-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Iniciar Revisão (Chefia da unidade está revisando — Status: Em revisão)"
                >
                  <EyeIcon class="h-4 w-4" />
                </button>

                <!-- Etapa 3 -> 4: Chefia da unidade encaminha à DIVGP (Aguardando DIVGP) -->
                <button 
                  v-if="row.grade_id && ['Enviada_Superior', 'Enviada', 'Aguardando_Revisao', 'Em_Revisao', 'Rascunho', 'Em_Elaboracao', 'Devolvida', 'Devolvida_Correcao'].includes(row.grade_status) && !isDivgpOnlyProfile && (isTopLevelForSelectedUnit || authStore.isAdmin)" 
                  @click="enviarDivgpSingleGrade(row.grade_id)" 
                  class="p-1 text-indigo-600 hover:bg-indigo-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Encaminhar à DIVGP (Lote encaminhado à DIVGP — Status: Aguardando DIVGP)"
                >
                  <MegaphoneIcon class="h-4 w-4" />
                </button>

                <!-- Etapa 4 -> 5: DIVGP inicia análise (Em análise DIVGP) -->
                <button 
                  v-if="row.grade_id && ['Aguardando_DIVGP'].includes(row.grade_status) && authStore.isAdmin" 
                  @click="iniciarAnaliseDivgpSingleGrade(row.grade_id)" 
                  class="p-1 text-cyan-700 hover:bg-cyan-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Iniciar Análise DIVGP (DIVGP está analisando — Status: Em análise DIVGP)"
                >
                  <MagnifyingGlassIcon class="h-4 w-4" />
                </button>

                <!-- Etapa 5 -> 7: DIVGP aprova para publicação (Aprovada) -->
                <button 
                  v-if="row.grade_id && ['Aguardando_DIVGP', 'Em_Analise_DIVGP'].includes(row.grade_status) && authStore.isAdmin" 
                  @click="aprovarSingleGrade(row.grade_id)" 
                  class="p-1 text-amber-600 hover:bg-amber-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Aprovar Escala (Aprovada para publicação — Status: Aprovada)"
                >
                  <CheckCircleIcon class="h-4 w-4" />
                </button>

                <!-- Etapa 7 -> 8: Publicar Escala (Publicada - Escala disponibilizada para consulta) -->
                <button 
                  v-if="row.grade_id && row.grade_status !== 'Publicada' && authStore.isAdmin" 
                  @click="publishSingleGrade(row.grade_id)" 
                  class="p-1 text-emerald-600 hover:bg-emerald-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Publicar Escala (Escala disponibilizada para consulta — Status: Publicada)"
                >
                  <CheckCircleIcon class="h-4 w-4" />
                </button>

                <!-- Etapa -> 6: Devolver para correção (Chefia da Unidade devolve antes da DIVGP; após envio à DIVGP, somente a DIVGP devolve) -->
                <button 
                  v-if="row.grade_id && (
                    (['Enviada_Superior', 'Enviada', 'Aguardando_Revisao', 'Em_Revisao'].includes(row.grade_status) && (isTopLevelForSelectedUnit || authStore.isAdmin))
                    || (['Aguardando_DIVGP', 'Em_Analise_DIVGP', 'Aprovada'].includes(row.grade_status) && authStore.isAdmin)
                  )" 
                  @click="openDevolverModal(row)" 
                  class="p-1 text-rose-600 hover:bg-rose-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Devolver para correção (Retorna ao órgão de origem — Status: Devolvida para correção)"
                >
                  <ArrowUturnLeftIcon class="h-4 w-4" />
                </button>

                <!-- Botão Imprimir Escala Individual do Colaborador -->
                <button 
                  v-if="row.grade_id" 
                  @click="imprimirEscalaSelecionada([row])" 
                  class="p-1 text-emerald-700 hover:bg-emerald-50 rounded transition-colors inline-flex cursor-pointer"
                  title="Imprimir / Salvar PDF da escala deste colaborador"
                >
                  <PrinterIcon class="h-4 w-4" />
                </button>

                <!-- Botão Histórico de Movimentações da Escala -->
                <button 
                  v-if="row.grade_id" 
                  @click="openHistoricoGradeModal(row)" 
                  class="p-1 text-slate-600 hover:bg-slate-100 rounded transition-colors inline-flex cursor-pointer"
                  title="Ver Histórico de Movimentações (Quem enviou, revisou, aprovou ou devolveu)"
                >
                  <ClockIcon class="h-4 w-4" />
                </button>

                <!-- Edit / View button (Publicada definitiva; POSTO só edita Em elaboração / sem status; avaliação DIVGP bloqueada para não-DIVGP) -->
                <button 
                  v-if="isRowBloqueadaParaUsuario(row)" 
                  @click="openEditarGrade(row)" 
                  class="p-1 text-slate-500 hover:bg-slate-100 rounded transition-colors inline-flex cursor-pointer"
                  :title="row.grade_status === 'Publicada' ? 'Visualizar Escala (Publicada — Definitiva e bloqueada para alteração)' : (isPostoScopedManager ? 'Visualizar Escala (Posto de Serviço só pode editar escalas Em elaboração ou sem status)' : 'Visualizar Escala (Em avaliação pela DIVGP — somente a DIVGP pode alterar o status)')"
                >
                  <EyeIcon class="h-4 w-4" />
                </button>
                <button 
                  v-else 
                  @click="openEditarGrade(row)" 
                  class="p-1 text-paper-primary hover:bg-paper-primary/10 rounded transition-colors inline-flex cursor-pointer"
                  title="Editar Escala"
                >
                  <PencilSquareIcon class="h-4 w-4" />
                </button>

                <!-- Delete button (bloqueado quando linha é somente visualização para o usuário) -->
                <button 
                  v-if="row.grade_id && !isRowBloqueadaParaUsuario(row)" 
                  @click="deleteGrade(row.grade_id)" 
                  class="p-1 text-paper-danger hover:bg-paper-danger/10 rounded transition-colors inline-flex cursor-pointer"
                  title="Excluir Escala"
                >
                  <TrashIcon class="h-4 w-4" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Footer Legend -->
      <div class="px-5 py-3 bg-gray-50/80 border-t border-gray-200 flex flex-wrap items-center justify-between gap-3 text-xs text-gray-600">
        <div class="flex flex-wrap items-center gap-3">
          <span class="font-bold text-gray-700 uppercase tracking-wider text-[11px]">Legendas:</span>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-blue-100 text-blue-800">M</span>
            <span>Manhã</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-amber-100 text-amber-800">T</span>
            <span>Tarde</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-purple-100 text-purple-800">N</span>
            <span>Noite</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-emerald-100 text-emerald-800">D</span>
            <span>Diurno</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-rose-100 text-rose-700">FE</span>
            <span>Férias</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block px-1 py-0.5 rounded text-[9px] font-bold text-center bg-cyan-100 text-cyan-800 border border-cyan-300">ABONO</span>
            <span>Abono (CH do Dia)</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-flex items-center justify-center w-5 py-0.5 rounded text-[9px] font-bold bg-teal-50 text-teal-700 border border-dashed border-teal-400">M</span>
            <span class="text-teal-800 font-medium">Plantão em Outra Unidade (Carga Dividida)</span>
          </div>
        </div>
        <div class="flex items-center gap-3 text-[11px] text-gray-500">
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-3.5 h-3.5 bg-amber-100 border-l-2 border-l-amber-500 border border-amber-300 rounded-xs"></span>
            <span>Escalado no dia selecionado</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-3 h-3 bg-gray-100 border border-gray-300 rounded-xs"></span>
            <span>Fim de semana</span>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================ -->
    <!-- VISÃO 2: CALENDÁRIO MENSAL COM PROFISSIONAIS ALOCADOS POR DIA -->
    <!-- ============================================================ -->
    <div v-else class="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
      <!-- Calendar Header -->
      <div class="bg-paper-sidebar text-white px-5 py-3.5 flex flex-wrap justify-between items-center gap-3">
        <div class="flex items-center gap-2 flex-wrap">
          <div class="flex items-center gap-2">
            <CalendarIcon class="h-5 w-5 text-blue-200" />
            <h3 class="font-semibold text-sm">
              Visão Calendário · {{ getUnidadeNomeDisplay() }} · {{ mesesNomes[selectedMes - 1] }} / {{ selectedAno }}
            </h3>
          </div>
          <span class="text-xs bg-blue-500/30 text-blue-100 px-2.5 py-0.5 rounded-full font-medium">
            {{ sortedMatrixData.length }} colaborador(es) no filtro
          </span>
          <!-- Active filters chips -->
          <div v-if="activeFiltersList.length > 0" class="flex items-center gap-1.5 flex-wrap">
            <span 
              v-for="(f, fIdx) in activeFiltersList" 
              :key="fIdx"
              class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-xs font-medium bg-white/15 text-white border border-white/20 shadow-2xs"
            >
              <span class="text-blue-200 text-[10px] font-bold uppercase tracking-wider">{{ f.label }}:</span>
              <span class="font-semibold text-amber-300">{{ f.value }}</span>
            </span>
          </div>
        </div>

        <!-- Legenda rápida no topo do calendário -->
        <div class="flex items-center gap-2.5 text-xs text-blue-200">
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-blue-100 border border-blue-300 inline-block"></span> M</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-amber-100 border border-amber-300 inline-block"></span> T</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-purple-100 border border-purple-300 inline-block"></span> N</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-emerald-100 border border-emerald-300 inline-block"></span> D</span>
          <span class="inline-flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-xs bg-rose-100 border border-rose-300 inline-block"></span> FE</span>
        </div>
      </div>

      <!-- Loading State -->
      <div v-if="loading" class="p-16 text-center text-gray-500">
        <div class="flex flex-col items-center justify-center gap-3">
          <div class="w-10 h-10 border-4 border-paper-primary border-t-transparent rounded-full animate-spin"></div>
          <span class="text-sm font-medium">Carregando calendário de escalas...</span>
        </div>
      </div>

      <!-- Empty State -->
      <div v-else-if="sortedMatrixData.length === 0" class="p-16 text-center text-gray-500">
        <p class="font-semibold text-gray-700 text-base">Nenhum colaborador encontrado para os filtros selecionados.</p>
        <p class="text-xs text-gray-400 mt-1">Selecione uma unidade ou ajuste os filtros para ver a distribuição diária.</p>
      </div>

      <!-- Calendar Month Grid -->
      <div v-else class="p-4 sm:p-5">
        <!-- Dias da Semana Header (Dom - Sáb) -->
        <div class="grid grid-cols-7 gap-2 mb-2 notranslate" translate="no">
          <div 
            v-for="(nomeDia, dIdx) in diasSemanaNomes" 
            :key="dIdx"
            class="text-center py-2 text-xs font-bold uppercase tracking-wider rounded-lg notranslate"
            :class="(dIdx === 0 || dIdx === 6) ? 'bg-gray-100 text-gray-500' : 'bg-slate-50 text-paper-sidebar'"
            translate="no"
          >
            {{ nomeDia }}
          </div>
        </div>

        <!-- Grid de Células do Mês -->
        <div class="grid grid-cols-7 gap-2">
          <!-- Células vazias de offset antes do dia 1 -->
          <div 
            v-for="offset in calendarStartOffset" 
            :key="'offset-' + offset"
            class="min-h-[140px] bg-gray-50/50 rounded-xl border border-dashed border-gray-200/80 p-2 opacity-40 select-none"
          ></div>

          <!-- Células de cada dia do mês -->
          <div 
            v-for="cell in calendarDaysGrid" 
            :key="cell.dia"
            class="min-h-[140px] rounded-xl border p-2 flex flex-col transition-all duration-150 hover:shadow-md"
            :class="[
              cell.feriadoNome ? 'bg-rose-50/30 border-rose-200 ring-1 ring-rose-200/50' : 
              (cell.isWeekend ? 'bg-slate-50/70 border-gray-200' : 'bg-white border-gray-200 hover:border-paper-primary/40')
            ]"
          >
            <!-- Day Cell Header -->
            <div class="flex items-center justify-between pb-1.5 mb-1.5 border-b border-gray-100">
              <div class="flex items-center gap-1.5">
                <span 
                  class="font-black text-sm w-7 h-7 flex items-center justify-center rounded-lg"
                  :class="cell.feriadoNome ? 'bg-rose-500 text-white shadow-2xs' : (cell.isWeekend ? 'bg-gray-200 text-gray-700' : 'bg-paper-primary/10 text-paper-primary')"
                >
                  {{ cell.dia }}
                </span>
                <span 
                  v-if="cell.feriadoNome" 
                  class="text-[10px] font-bold text-rose-700 truncate max-w-[110px]"
                  :title="'Feriado: ' + cell.feriadoNome"
                >
                  {{ cell.feriadoNome }}
                </span>
              </div>

              <!-- Contagem de profissionais alocados no dia -->
              <span 
                class="text-[10.5px] font-bold px-1.5 py-0.5 rounded-full"
                :class="cell.alocados.length > 0 ? 'bg-emerald-100 text-emerald-800 border border-emerald-200' : 'bg-gray-100 text-gray-400'"
                :title="`${cell.alocados.length} profissional(is) alocado(s) neste dia`"
              >
                {{ cell.alocados.length }}
              </span>
            </div>

            <!-- Lista de Profissionais Alocados no Dia -->
            <div class="flex-1 overflow-y-auto space-y-1 max-h-[170px] pr-0.5 scrollbar-thin">
              <template v-if="cell.alocados.length > 0">
                <div 
                  v-for="(alocado, aIdx) in cell.alocados.slice(0, 5)" 
                  :key="aIdx"
                  @click="openEditarGrade(alocado.colaborador)"
                  class="flex items-center gap-1.5 p-1 rounded-md text-[11px] hover:bg-paper-primary/10 transition-colors cursor-pointer border border-transparent hover:border-paper-primary/20 group"
                  :title="`${alocado.colaborador.nome} (${alocado.colaborador.cargo || 'Sem Cargo'}) - Turno: ${alocado.sigla} - Clique para abrir detalhes/editar`"
                >
                  <!-- Badge do Turno / Sigla -->
                  <span 
                    class="w-5 h-4.5 rounded text-[9.5px] font-black flex items-center justify-center shrink-0 uppercase shadow-2xs"
                    :class="alocado.is_outra_unidade 
                      ? 'border border-dashed border-teal-500 bg-teal-50 text-teal-800' 
                      : getSiglaBadgeClass(alocado.sigla)"
                  >
                    {{ alocado.sigla || 'P' }}
                  </span>

                  <!-- Nome do Colaborador e Cargo -->
                  <div class="truncate flex-1 min-w-0">
                    <p class="font-medium text-gray-800 text-[10.5px] leading-tight truncate group-hover:text-paper-primary">
                      {{ alocado.colaborador.nome }}
                    </p>
                    <p v-if="alocado.colaborador.cargo && alocado.colaborador.cargo !== '-'" class="text-[9px] text-gray-400 truncate leading-none mt-0.5">
                      {{ alocado.colaborador.cargo }}
                    </p>
                  </div>
                </div>

                <!-- Botão "Mais N profissionais" caso exceda 5 -->
                <button 
                  v-if="cell.alocados.length > 5"
                  @click="openCalendarDiaDetalhes(cell)"
                  class="w-full text-center py-1 text-[10.5px] font-semibold text-paper-primary hover:text-paper-primary-hover hover:bg-paper-primary/5 rounded border border-dashed border-paper-primary/30 transition-colors cursor-pointer"
                  title="Clique para ver todos os profissionais escalados neste dia"
                >
                  +{{ cell.alocados.length - 5 }} mais profissionais
                </button>
              </template>

              <!-- Sem profissionais alocados -->
              <div v-else class="h-full flex items-center justify-center text-[10.5px] text-gray-300 italic py-4">
                Nenhum escalado
              </div>
            </div>

            <!-- Botão Ver Todos no rodapé da célula se houver alocados -->
            <div v-if="cell.alocados.length > 0" class="pt-1 mt-1 border-t border-gray-100 flex justify-end">
              <button 
                type="button" 
                @click="openCalendarDiaDetalhes(cell)"
                class="text-[10px] text-gray-500 hover:text-paper-primary font-medium transition-colors cursor-pointer inline-flex items-center gap-0.5"
                title="Expandir lista completa de profissionais deste dia"
              >
                <span>Ver lista completa</span>
                <span>→</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Calendar Footer Legend -->
      <div class="px-5 py-3 bg-gray-50/80 border-t border-gray-200 flex flex-wrap items-center justify-between gap-3 text-xs text-gray-600">
        <div class="flex flex-wrap items-center gap-3">
          <span class="font-bold text-gray-700 uppercase tracking-wider text-[11px]">Legendas de Turno:</span>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-blue-100 text-blue-800">M</span>
            <span>Manhã</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-amber-100 text-amber-800">T</span>
            <span>Tarde</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-purple-100 text-purple-800">N</span>
            <span>Noite</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-emerald-100 text-emerald-800">D</span>
            <span>Diurno</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block w-5 py-0.5 rounded text-[10px] font-bold text-center bg-rose-100 text-rose-700">FE</span>
            <span>Férias</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-block px-1 py-0.5 rounded text-[9px] font-bold text-center bg-cyan-100 text-cyan-800 border border-cyan-300">ABONO</span>
            <span>Abono (CH do Dia)</span>
          </div>
          <div class="flex items-center gap-1.5">
            <span class="inline-flex items-center justify-center w-5 py-0.5 rounded text-[9px] font-bold bg-teal-50 text-teal-700 border border-dashed border-teal-400">EXT</span>
            <span class="text-teal-800 font-medium">Outra Unidade</span>
          </div>
        </div>
        <div class="text-[11px] text-gray-500">
          Dica: Clique no nome do colaborador ou em "Ver lista completa" para visualizar e editar os plantões.
        </div>
      </div>
    </div>

    <!-- ============================================================ -->
    <!-- MODAL DE DETALHES DE PROFISSIONAIS DO DIA NO CALENDÁRIO -->
    <!-- ============================================================ -->
    <div v-if="calendarDiaDetalhes" class="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center z-50 p-4 transition-all">
      <div class="bg-white rounded-xl shadow-2xl w-full max-w-2xl max-h-[85vh] overflow-hidden flex flex-col transform transition-all">
        <!-- Header -->
        <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center bg-paper-sidebar text-white shrink-0">
          <div>
            <h3 class="text-lg font-bold flex items-center gap-2">
              <CalendarIcon class="h-5 w-5 text-blue-200" />
              <span>Dia {{ calendarDiaDetalhes.dia }} de {{ mesesNomes[selectedMes - 1] }} de {{ selectedAno }}</span>
              <span class="text-sm font-normal text-blue-200">({{ calendarDiaDetalhes.diaSemanaNome }})</span>
            </h3>
            <p v-if="calendarDiaDetalhes.feriadoNome" class="text-xs text-rose-300 font-bold mt-0.5">
              🎉 Feriado: {{ calendarDiaDetalhes.feriadoNome }}
            </p>
            <p v-else class="text-xs text-blue-200 mt-0.5">
              {{ getUnidadeNomeDisplay() }} · Total: {{ calendarDiaDetalhes.alocados.length }} profissional(is) alocado(s)
            </p>
          </div>
          <button 
            type="button" 
            @click="closeCalendarDiaDetalhes"
            class="text-gray-300 hover:text-white p-1 rounded-lg hover:bg-white/10 transition-colors cursor-pointer"
          >
            <XMarkIcon class="h-6 w-6" />
          </button>
        </div>

        <!-- Body: Lista Completa dos Colaboradores Alocados -->
        <div class="p-5 overflow-y-auto max-h-[60vh] space-y-2">
          <div 
            v-for="(alocado, idx) in calendarDiaDetalhes.alocados" 
            :key="idx"
            class="flex items-center justify-between p-3 rounded-xl border border-gray-200 hover:border-paper-primary/40 bg-gray-50/50 hover:bg-white transition-all shadow-2xs"
          >
            <div class="flex items-center gap-3">
              <!-- Badge da Sigla do Turno -->
              <span 
                class="w-8 h-8 rounded-lg text-xs font-black flex items-center justify-center uppercase shadow-xs shrink-0"
                :class="alocado.is_outra_unidade 
                  ? 'border-2 border-dashed border-teal-500 bg-teal-50 text-teal-800' 
                  : getSiglaBadgeClass(alocado.sigla)"
              >
                {{ alocado.sigla || 'P' }}
              </span>

              <div>
                <p class="font-bold text-gray-900 text-sm">
                  {{ alocado.colaborador.nome }}
                  <span v-if="alocado.colaborador.matricula" class="text-xs font-normal text-gray-500">
                    ({{ alocado.colaborador.matricula }})
                  </span>
                </p>
                <div class="flex items-center gap-2 text-xs text-gray-500 mt-0.5 flex-wrap">
                  <span v-if="alocado.colaborador.cargo && alocado.colaborador.cargo !== '-'" class="font-medium text-gray-700">
                    🏷️ {{ alocado.colaborador.cargo }}
                  </span>
                  <span v-if="alocado.colaborador.posto_nome" class="text-blue-700 font-medium">
                    📍 {{ alocado.colaborador.posto_nome }}
                  </span>
                  <span v-if="alocado.is_ferias" class="text-rose-600 font-bold bg-rose-50 px-1.5 py-0.2 rounded border border-rose-200">
                    🏖️ Férias
                  </span>
                  <span v-if="alocado.is_outra_unidade" class="text-teal-700 font-bold bg-teal-50 px-1.5 py-0.2 rounded border border-teal-200">
                    🌐 Outra Unidade
                  </span>
                </div>
              </div>
            </div>

            <!-- Ações -->
            <div class="flex items-center gap-2">
              <button 
                type="button" 
                @click="closeCalendarDiaDetalhes(); openEditarGrade(alocado.colaborador)"
                class="px-3 py-1.5 bg-paper-primary hover:bg-paper-primary-hover text-white rounded-lg text-xs font-semibold transition-all shadow-xs inline-flex items-center gap-1 cursor-pointer"
              >
                <PencilSquareIcon class="h-3.5 w-3.5" />
                <span>Ver / Editar Escala</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-6 py-3 border-t border-gray-200 bg-gray-50 flex justify-end shrink-0">
          <button 
            type="button" 
            @click="closeCalendarDiaDetalhes"
            class="px-4 py-2 bg-white hover:bg-gray-100 text-gray-700 border border-gray-300 rounded-lg text-sm font-medium transition-colors cursor-pointer"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

    <!-- ============================================================ -->
    <!-- MODAL 1: CRIAR / EDITAR ESCALA DO COLABORADOR -->
    <!-- ============================================================ -->
    <div v-if="showCriarModal" class="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center z-50 p-4 transition-all">
      <div class="bg-white rounded-xl shadow-2xl w-full max-w-4xl max-h-[92vh] overflow-hidden flex flex-col transform transition-all">
        <!-- Modal Header -->
        <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center bg-paper-sidebar text-white shrink-0">
          <div>
            <h3 class="text-lg font-bold">
              {{ (isEditingCollaborator || editingGradeId) ? 'Editar Escala do Colaborador' : 'Criar Nova Escala' }}
            </h3>
            <p class="text-xs text-blue-200">
              Período: {{ mesesNomes[criarForm.mes - 1] }} / {{ criarForm.ano }}
            </p>
          </div>
          <button @click="closeCriarModal" class="text-white hover:text-gray-300 text-xl font-bold p-1 cursor-pointer">&times;</button>
        </div>

        <!-- Modal Body -->
        <div ref="modalBodyRef" class="p-6 overflow-y-auto space-y-5 flex-1">
          <div v-if="modalError" class="bg-rose-50 border-2 border-rose-300 text-rose-800 p-4 rounded-xl text-sm font-semibold flex items-start justify-between gap-3 shadow-xs">
            <div class="flex items-start gap-2.5">
              <span class="text-rose-600 text-base leading-none mt-0.5">⚠️</span>
              <div>
                <p class="font-bold text-rose-900">Não foi possível salvar a escala:</p>
                <p class="text-xs text-rose-700 mt-0.5 font-normal">{{ modalError }}</p>
              </div>
            </div>
            <button type="button" @click="modalError = ''" class="text-rose-400 hover:text-rose-700 p-1 cursor-pointer">
              &times;
            </button>
          </div>

          <!-- Lock Banner if Published, POSTO read-only status, or in DIVGP evaluation (non-DIVGP) -->
          <div 
            v-if="isGradeBloqueada" 
            class="p-3.5 bg-rose-50 rounded-xl border border-rose-200 text-xs text-rose-900 flex items-start gap-2.5 shadow-xs"
          >
            <LockClosedIcon class="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
            <div>
              <p class="font-bold text-rose-950">
                <template v-if="isGradePublicada">
                  Escala Publicada (Definitiva — Bloqueada para Alteração):
                </template>
                <template v-else-if="isPostoScopedManager">
                  Escala Somente Visualização (Posto de Serviço):
                </template>
                <template v-else>
                  Escala em Avaliação pela DIVGP (Bloqueada para Alteração):
                </template>
              </p>
              <p class="mt-0.5 text-rose-800">
                <template v-if="isGradePublicada">
                  Esta escala já foi homologada e publicada para consulta. Escalas publicadas são definitivas e não podem mais ter o status ou os turnos alterados.
                </template>
                <template v-else-if="isPostoScopedManager">
                  O perfil de Posto de Serviço só pode editar escalas no status <b>Em elaboração</b> ou sem status. Esta escala está em <b>{{ getStatusDisplayLabel(editingGradeStatusOriginal) }}</b> e está disponível apenas para visualização.
                </template>
                <template v-else>
                  Esta escala já foi encaminhada para avaliação da DIVGP. Somente a DIVGP pode alterar o status dela ou devolvê-la para ajustes na unidade de origem.
                </template>
              </p>
            </div>
          </div>

          <!-- Aviso de ajuste após devolução -->
          <div
            v-else-if="editingGradeId && ['Devolvida', 'Devolvida_Correcao'].includes(editingGradeStatusOriginal) && !authStore.isAdmin"
            class="p-3 bg-amber-50 rounded-xl border border-amber-200 text-xs text-amber-950 flex items-start gap-2 shadow-xs"
          >
            <span class="text-sm leading-none mt-0.5">↩</span>
            <div>
              <p class="font-bold">Escala devolvida para ajustes no órgão de origem</p>
              <p class="text-amber-800 mt-0.5">
                Realize as correções necessárias e salve a escala. Ao salvar, o status será atualizado automaticamente para <b>Em elaboração</b> para que possa ser reenviada.
              </p>
            </div>
          </div>

          <!-- Basic Data Selection -->
          <!-- Modo Edição: exibe TODOS os dados do colaborador, cargo, matrícula, vínculo e lotação informativos e bloqueados (somente leitura), sem permitir alteração indevida -->
          <div v-if="isEditingCollaborator || editingGradeId" class="bg-slate-50 border border-slate-200 rounded-xl p-4 shadow-xs">
            <div class="flex items-center justify-between border-b border-slate-200 pb-3 mb-3">
              <div class="flex items-center gap-3">
                <div class="w-11 h-11 rounded-full bg-paper-primary/10 text-paper-primary flex items-center justify-center font-bold text-base border border-paper-primary/20">
                  {{ (selectedFuncionarioObj?.nome || 'C').charAt(0) }}
                </div>
                <div>
                  <div class="flex items-center gap-2">
                    <h4 class="font-bold text-base text-gray-900 leading-tight">
                      {{ selectedFuncionarioObj?.nome }}
                    </h4>
                    <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-200 text-slate-700">
                      ID #{{ selectedFuncionarioObj?.id }}
                    </span>
                  </div>
                  <div class="flex flex-wrap items-center gap-2 mt-1 text-xs text-gray-600">
                    <span>SIAPE / Matrícula: <b class="font-mono text-gray-900">{{ selectedFuncionarioObj?.matricula }}</b></span>
                    <span>·</span>
                    <span>Vínculo: <b class="text-gray-900">{{ selectedFuncionarioObj?.vinculo?.nome || 'CLT/RJU' }}</b></span>
                    <span>·</span>
                    <span>Escala Padrão: <b class="text-purple-800 font-mono">{{ selectedFuncionarioObj?.escala?.sigla || selectedFuncionarioObj?.escala?.codigo || '-' }}</b></span>
                  </div>
                </div>
              </div>
              <div class="flex flex-col items-end gap-1">
                <span class="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-300 flex items-center gap-1 shadow-xs">
                  <span>🔒</span>
                  <span>Cadastro Protegido</span>
                </span>
                <span class="text-[10px] text-gray-400">Nome, Matrícula e Lotação fixos</span>
              </div>
            </div>

            <!-- Dados Detalhados de Lotação e Cargo (Bloqueados para Edição) -->
            <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 bg-white p-3 rounded-lg border border-slate-200/80 text-xs">
              <div>
                <span class="text-gray-400 block uppercase tracking-wider text-[10px] font-bold">Unidade / Lotação (UORG)</span>
                <span class="font-bold text-gray-800 mt-0.5 block truncate" :title="unidades.find(u => u.id === criarForm.unidade_id)?.nome">
                  🏛️ {{ unidades.find(u => u.id === criarForm.unidade_id)?.nome || 'Unidade ' + criarForm.unidade_id }}
                </span>
              </div>

              <div>
                <span class="text-gray-400 block uppercase tracking-wider text-[10px] font-bold">Posto de Serviço (Escala por Posto)</span>
                <select
                  v-if="postosVinculadosAoColaboradorModal.length > 1"
                  v-model="criarForm.posto_id"
                  @change="onModalPostoEditChange"
                  class="mt-0.5 w-full text-xs font-bold text-paper-sidebar bg-amber-50/80 border border-amber-300 rounded-md px-2 py-1 focus:ring-1 focus:ring-paper-primary cursor-pointer"
                  title="Alterne o Posto de Serviço para editar ou incluir a escala deste colaborador em cada posto separadamente"
                >
                  <option v-for="p in postosVinculadosAoColaboradorModal" :key="p.id" :value="p.id">
                    📍 {{ p.nome }} {{ p.unidade_nome ? `(${p.unidade_nome})` : '' }}
                  </option>
                </select>
                <span v-else class="font-bold text-gray-800 mt-0.5 block truncate">
                  📍 {{ todosPostos.find(p => p.id === criarForm.posto_id)?.nome || 'Geral (Todos)' }}
                </span>
              </div>

              <div>
                <span class="text-gray-400 block uppercase tracking-wider text-[10px] font-bold">Cargo Efetivo</span>
                <span class="font-bold text-blue-900 mt-0.5 block truncate" :title="selectedFuncionarioObj?.cargo?.nome">
                  💼 {{ selectedFuncionarioObj?.cargo?.nome || 'Não informado' }}
                </span>
              </div>

              <div>
                <span class="text-gray-400 block uppercase tracking-wider text-[10px] font-bold">Carga Horária Semanal</span>
                <span class="font-bold text-emerald-800 mt-0.5 block">
                  ⏱️ {{ selectedFuncionarioObj?.carga_horaria || selectedFuncionarioObj?.cargo?.carga_horaria || 40 }}h / semana
                </span>
              </div>
            </div>
          </div>

          <!-- Modo Criação Nova: permite selecionar Unidade, Posto e Colaborador -->
          <div v-else class="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div class="form-group mb-0">
              <label class="form-label">Unidade <span class="text-red-500">*</span></label>
              <select 
                v-model="criarForm.unidade_id" 
                @change="onCriarUnidadeChange"
                :disabled="isSingleUnitScopedManager"
                class="form-control disabled:bg-gray-100 disabled:text-gray-700 disabled:cursor-not-allowed"
                required
              >
                <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">
                  {{ u.nome }} {{ u.sigla ? `(${u.sigla})` : '' }}
                </option>
              </select>
            </div>

            <div class="form-group mb-0">
              <label class="form-label">Posto de Serviço</label>
              <select 
                v-model="criarForm.posto_id" 
                @change="onCriarPostoChange"
                :disabled="isSinglePostoScopedManager"
                class="form-control disabled:bg-gray-100 disabled:text-gray-700 disabled:cursor-not-allowed"
              >
                <option v-if="!isPostoScopedManager" :value="null">Geral (Todos)</option>
                <option v-for="p in todosPostos.filter(x => (x.uorg_id === criarForm.unidade_id || x.unidade_id === criarForm.unidade_id) && (isPostoScopedManager ? (userScope?.posto_ids || []).includes(x.id) : postoIdsComFuncionarios.has(x.id))).sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }))" :key="p.id" :value="p.id">
                  {{ p.nome }}
                </option>
              </select>
            </div>

            <div class="form-group mb-0 md:col-span-2">
              <label class="form-label">Colaborador <span class="text-red-500">*</span></label>
              <select 
                v-model="criarForm.funcionario_id" 
                @change="onFuncionarioChange"
                class="form-control"
                required
              >
                <option :value="0" disabled>Selecione o colaborador...</option>
                <option v-for="f in funcionariosDisponiveis" :key="f.id" :value="f.id">
                  {{ f.nome }} ({{ f.matricula }}) — {{ f.cargo?.nome || '' }}
                </option>
              </select>
              <p v-if="criarForm.unidade_id && funcionariosDisponiveis.length === 0" class="text-[10px] text-amber-600 mt-1">
                Nenhum colaborador lotado nesta unidade{{ criarForm.posto_id ? '/posto' : '' }}.
              </p>
              <p v-else-if="criarForm.unidade_id" class="text-[10px] text-gray-500 mt-1">
                {{ funcionariosDisponiveis.length }} colaborador(es) disponível(is)
              </p>
            </div>
          </div>

          <!-- Carga Horária Informada e Status Atual (somente exibição — sem combo de alteração de status) -->
          <div class="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
            <div class="form-group mb-0">
              <label class="form-label">
                Carga Horária (Mensal - h) <span class="text-red-500">*</span>
              </label>
              <input
                v-model="criarForm.carga_horaria_informada"
                type="number"
                min="1"
                step="0.5"
                required
                :disabled="isGradeBloqueada"
                placeholder="Informe a carga horária mensal"
                class="form-control font-mono font-semibold"
              />
            </div>

            <div class="form-group mb-0 md:col-span-2 flex items-center justify-between bg-gray-50 border border-gray-200 rounded-lg px-3.5 py-2.5">
              <span class="text-xs font-semibold text-gray-600 uppercase">Status Atual da Escala</span>
              <span
                class="px-2.5 py-1 rounded-full text-xs font-bold border inline-flex items-center gap-1"
                :class="getStatusBadgeClass(editingGradeId ? editingGradeStatusOriginal : 'Rascunho')"
              >
                {{ getStatusDisplayLabel(editingGradeId ? editingGradeStatusOriginal : 'Rascunho') }}
              </span>
            </div>
          </div>

          <!-- Multi-unit notice if collaborator is linked to 2+ units -->
          <div 
            v-if="periodosFeriasMesCriar.length > 0" 
            class="p-3.5 bg-rose-50 rounded-xl border border-rose-200 text-xs text-rose-900 flex items-start gap-2.5 shadow-xs"
          >
            <span class="text-lg leading-none mt-0.5">🏖️</span>
            <div>
              <p class="font-bold text-rose-950">
                Período de Férias Vigente no Mês (Bloqueio de Inclusão de Escala):
              </p>
              <p class="mt-0.5 text-rose-800">
                O colaborador possui férias cadastradas em:
                <span class="font-bold">
                  {{ periodosFeriasMesCriar.map((p: any) => `${formatDateBR(p.data_inicio)} a ${formatDateBR(p.data_fim)}`).join(' · ') }}
                </span>.
                Os dias compreendidos neste período estão preenchidos automaticamente com <b class="font-mono bg-rose-100 px-1 py-0.2 rounded border border-rose-300">FE</b> e bloqueados para inclusão de outra escala.
              </p>
            </div>
          </div>

          <div 
            v-if="selectedFuncionarioObj && selectedFuncionarioObj.lotacoes && selectedFuncionarioObj.lotacoes.length > 1" 
            class="p-3.5 bg-amber-50 rounded-xl border border-amber-200 text-xs text-amber-900 flex items-start gap-2.5 shadow-xs"
          >
            <span class="text-lg leading-none mt-0.5">⚡</span>
            <div>
              <p class="font-bold text-amber-950">
                Colaborador com Múltiplas Lotações / Carga Horária Dividida:
              </p>
              <p class="mt-0.5 text-amber-800">
                Atua em: <span class="font-semibold">{{ formatLotacoesComPostoModal(selectedFuncionarioObj.lotacoes) }}</span>.
                Você está configurando a escala para a unidade <span class="font-semibold text-amber-950 underline">{{ unidades.find(u => u.id === Number(criarForm.unidade_id))?.nome || 'selecionada' }}</span>
                <template v-if="getPostoNomeModalAtual()">
                  · Posto de Serviço: <span class="font-semibold text-amber-950 underline">{{ getPostoNomeModalAtual() }}</span>
                </template>.
              </p>
            </div>
          </div>

          <!-- Quick Fill Assistant -->
          <div v-if="!isGradeBloqueada" class="bg-gray-50 p-4 rounded-xl border border-gray-200 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <h4 class="text-xs font-bold uppercase text-paper-sidebar tracking-wider">
                Preenchimento Rápido / Código da Escala
              </h4>
              <span class="text-[11px] text-gray-500">Aplica o código da escala selecionado aos dias úteis</span>
            </div>

            <!-- Holiday Notice in Modal (somente feriados oficiais, excluindo Ponto Facultativo) -->
            <div 
              v-if="Object.keys(feriadosOficiaisMesCriarMap).length > 0" 
              class="p-2.5 bg-rose-50/80 rounded-lg border border-rose-200/80 text-[11px] text-rose-800 flex items-center gap-2"
            >
              <span class="font-bold">📅 Feriados Oficiais em {{ mesesNomes[criarForm.mes - 1] }}:</span>
              <span>
                {{ Object.entries(feriadosOficiaisMesCriarMap).map(([d, nome]) => `Dia ${d} (${nome})`).join(' · ') }}
              </span>
            </div>

            <div class="flex flex-wrap items-center gap-3">
              <select v-model="quickFillSigla" class="form-control w-auto min-w-[240px] text-sm">
                <option value="">Selecione a Escala...</option>
                <optgroup v-if="sortedEscalas.length > 0" label="Escalas Cadastradas">
                  <option v-for="e in sortedEscalas" :key="e.id" :value="e.sigla">
                    {{ e.sigla }}{{ e.descricao ? ' - ' + e.descricao : '' }} ({{ formatTime(e.inicio_jornada) }} às {{ formatTime(e.fim_jornada) }}){{ e.apenas_assistenciais ? ' · Assistencial' : '' }}
                  </option>
                </optgroup>
                <optgroup v-if="sortedLegendas.length > 0" label="Legendas / Turnos Gerais">
                  <option v-for="l in sortedLegendas" :key="l.id" :value="l.sigla">
                    {{ l.sigla }} - {{ l.descricao }}
                  </option>
                </optgroup>
              </select>

              <!-- Botão para Selecionar Dias Específicos -->
              <button 
                type="button" 
                @click="openSelecionarDiasModal" 
                class="px-3.5 py-1.5 bg-paper-primary hover:bg-paper-primary-hover text-white rounded-md text-xs font-semibold transition-colors cursor-pointer flex items-center gap-1.5 shadow-xs"
                title="Abrir tela de calendário para marcar os dias específicos onde este código será aplicado"
              >
                <CalendarIcon class="h-4 w-4" />
                <span>Selecionar Dias...</span>
              </button>

              <button 
                type="button" 
                @click="applyQuickFill('weekdays')" 
                class="px-3 py-1.5 bg-blue-50 text-blue-700 border border-blue-200 rounded-md text-xs font-medium hover:bg-blue-100 transition-colors cursor-pointer"
              >
                Preencher Dias Úteis (Seg-Sex)
              </button>
              <button 
                type="button" 
                @click="applyQuickFill('all')" 
                class="px-3 py-1.5 bg-gray-200 text-gray-700 rounded-md text-xs font-medium hover:bg-gray-300 transition-colors cursor-pointer"
              >
                Preencher Todos os Dias
              </button>

              <label class="inline-flex items-center gap-1.5 text-xs text-gray-700 font-medium cursor-pointer ml-1 select-none">
                <input 
                  type="checkbox" 
                  v-model="respeitarFeriadosDiarista" 
                  class="rounded text-paper-primary focus:ring-paper-primary h-4 w-4"
                />
                <span>Respeitar Feriados (Folga Diaristas)</span>
              </label>

              <button 
                type="button" 
                @click="clearAllDias" 
                class="px-3 py-1.5 bg-rose-50 text-rose-700 border border-rose-200 rounded-md text-xs font-medium hover:bg-rose-100 transition-colors ml-auto cursor-pointer"
              >
                Limpar Todos
              </button>
            </div>
          </div>

          <!-- Live Workload Balance Card -->
          <div 
            v-if="selectedFuncionarioObj" 
            class="p-4 rounded-xl border transition-all"
            :class="[
              computedHorasCriarModal.ultrapassou 
                ? 'bg-rose-50 border-rose-300 text-rose-950 shadow-xs' 
                : (computedHorasCriarModal.usandoCargaInformada && computedHorasCriarModal.horasEscaladas === computedHorasCriarModal.tetoMensal 
                    ? 'bg-emerald-50 border-emerald-300 text-emerald-950 shadow-2xs' 
                    : 'bg-blue-50/70 border-blue-200 text-blue-950')
            ]"
          >
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span class="text-xs font-bold uppercase tracking-wider flex items-center gap-1.5">
                  <span v-if="computedHorasCriarModal.ultrapassou" class="text-rose-700">⚠️ Carga Horária Excedida</span>
                  <span v-else-if="computedHorasCriarModal.usandoCargaInformada && computedHorasCriarModal.horasEscaladas === computedHorasCriarModal.tetoMensal" class="text-emerald-700">🟢 Carga Horária 100% Preenchida</span>
                  <span v-else class="text-blue-800">⚖️ Acompanhamento de Carga Horária (Calculada × Informada)</span>
                </span>
                <div class="text-2xl font-extrabold font-mono mt-0.5 flex items-baseline gap-2">
                  <span :class="computedHorasCriarModal.ultrapassou ? 'text-rose-700' : (computedHorasCriarModal.usandoCargaInformada && computedHorasCriarModal.horasEscaladas === computedHorasCriarModal.tetoMensal ? 'text-emerald-700' : 'text-paper-sidebar')">
                    {{ computedHorasCriarModal.horasEscaladas }}h
                  </span>
                  <span v-if="computedHorasCriarModal.usandoCargaInformada" class="text-xs font-normal text-gray-500">
                    / carga horária informada de <b>{{ computedHorasCriarModal.tetoMensal }}h</b> (Cargo: {{ selectedFuncionarioObj?.cargo?.nome || 'Colaborador' }} - {{ computedHorasCriarModal.chSemanal }}h/sem)
                  </span>
                  <span v-else class="text-xs font-normal text-gray-500">
                    calculadas nos dias · informe a <b>Carga Horária (Mensal - h)</b> acima para comparar
                  </span>
                </div>
              </div>

              <div class="text-right">
                <div v-if="computedHorasCriarModal.horasOutrosPostos > 0" class="text-[11px] font-semibold text-teal-800 mb-1">
                  Neste posto: <b>{{ computedHorasCriarModal.horasPostoAtual }}h</b> · Outros postos: <b>+{{ computedHorasCriarModal.horasOutrosPostos }}h</b>
                </div>
                <span 
                  v-if="!computedHorasCriarModal.usandoCargaInformada"
                  class="text-xs font-semibold text-gray-600 bg-white/80 border border-gray-200 px-2.5 py-1 rounded-lg inline-block"
                >
                  Aguardando carga horária informada
                </span>
                <span 
                  v-else-if="computedHorasCriarModal.ultrapassou" 
                  class="px-3 py-1 rounded-lg text-xs font-bold bg-rose-600 text-white shadow-xs inline-block animate-pulse"
                >
                  Ultrapassou em +{{ computedHorasCriarModal.horasExcedentes }}h!
                </span>
                <span 
                  v-else-if="computedHorasCriarModal.saldoRestante > 0" 
                  class="text-xs font-bold text-blue-800 bg-blue-100/80 px-2.5 py-1 rounded-lg inline-block"
                >
                  Faltam {{ computedHorasCriarModal.saldoRestante }}h para completar
                </span>
                <span 
                  v-else 
                  class="px-2.5 py-1 rounded-lg text-xs font-bold bg-emerald-600 text-white inline-block shadow-2xs"
                >
                  ✓ Carga Ideal Completa
                </span>
              </div>
            </div>

            <!-- Progress Bar -->
            <div class="w-full bg-gray-200 rounded-full h-2.5 mt-3 overflow-hidden">
              <div 
                class="h-2.5 rounded-full transition-all duration-300"
                :class="[
                  computedHorasCriarModal.ultrapassou ? 'bg-rose-600' : 
                  (computedHorasCriarModal.usandoCargaInformada && computedHorasCriarModal.horasEscaladas === computedHorasCriarModal.tetoMensal ? 'bg-emerald-600' : 'bg-blue-600')
                ]"
                :style="{ width: computedHorasCriarModal.porcentagemAlocada + '%' }"
              ></div>
            </div>

            <p v-if="computedHorasCriarModal.ultrapassou" class="text-xs text-rose-700 font-semibold mt-2.5 flex items-center gap-1.5">
              <span>Aviso:</span> A carga horária calculada ({{ computedHorasCriarModal.horasEscaladas }}h) excede a carga horária informada ({{ computedHorasCriarModal.tetoMensal }}h).
            </p>
          </div>

          <!-- Day by day matrix editor -->
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <label class="form-label mb-0 flex items-center gap-2">
                <span class="font-bold text-sm text-gray-800">Alocação Diária (Dias 1 a {{ totalDiasMesCriar }})</span>
                <span class="text-xs font-normal text-gray-500">Mês de {{ mesesNomes[criarForm.mes - 1] }} / {{ criarForm.ano }}</span>
              </label>
              <span v-if="loadingPostoModal" class="text-xs text-paper-primary font-semibold animate-pulse">Carregando escala do posto...</span>
              <span v-else-if="!isGradeBloqueada" class="text-xs text-paper-primary font-medium">Selecione ou altere o código em cada dia</span>
              <span v-else class="text-xs text-amber-700 font-semibold bg-amber-50 px-2 py-0.5 rounded border border-amber-200">Modo Leitura (Bloqueada)</span>
            </div>

            <!-- Grade em Blocos de Dias para Atualização Direta -->
            <div class="grid grid-cols-4 sm:grid-cols-7 md:grid-cols-10 gap-2">
              <div 
                v-for="d in criarDias" 
                :key="'card-dia-' + d.dia"
                class="p-2 rounded-lg border text-center transition-all"
                :class="[
                  (d.is_ferias || isDiaFeriasColaborador(d.dia))
                    ? 'bg-rose-50/90 border-rose-300 shadow-xs'
                    : (isWeekendInMes(d.dia, criarForm.mes, criarForm.ano) 
                        ? 'bg-gray-100/90 border-gray-300' 
                        : 'bg-white border-gray-200 hover:border-paper-primary'),
                  d.legenda_sigla && !(d.is_ferias || isDiaFeriasColaborador(d.dia)) ? 'border-paper-primary/40 shadow-xs' : ''
                ]"
              >
                <div class="flex justify-between items-center text-[10px] text-gray-500 font-semibold mb-1">
                  <span class="font-bold" :class="(d.is_ferias || isDiaFeriasColaborador(d.dia)) ? 'text-rose-800' : 'text-gray-700'">Dia {{ d.dia }}</span>
                  <span v-if="d.is_ferias || isDiaFeriasColaborador(d.dia)" class="text-rose-600 font-extrabold">
                    FÉRIAS
                  </span>
                  <span v-else :class="feriadosOficiaisMesCriarSet.has(d.dia) ? 'text-rose-600 font-bold' : ''">
                    {{ feriadosOficiaisMesCriarSet.has(d.dia) ? 'FER' : getDiaSemanaSiglaMes(d.dia, criarForm.mes, criarForm.ano) }}
                  </span>
                </div>
                <select 
                  v-model="d.legenda_sigla" 
                  :disabled="isGradeBloqueada || d.is_ferias || isDiaFeriasColaborador(d.dia) || isDomingoFeriasColaborador(d.dia)"
                  :title="(d.is_ferias || isDiaFeriasColaborador(d.dia)) ? 'Período de férias cadastrado para o colaborador (bloqueado para alteração)' : (isDomingoFeriasColaborador(d.dia) ? 'Domingo durante período de férias (sem marcação de FE)' : '')"
                  :class="[
                    (d.is_ferias || isDiaFeriasColaborador(d.dia))
                      ? 'bg-rose-100/80 text-rose-800 border-rose-300 font-bold cursor-not-allowed opacity-90'
                      : (isGradeBloqueada ? 'bg-gray-50 text-gray-500 cursor-not-allowed' : 'bg-white cursor-pointer'),
                    d.legenda_sigla && !(d.is_ferias || isDiaFeriasColaborador(d.dia)) ? 'font-bold text-paper-sidebar border-paper-primary' : '',
                    !d.legenda_sigla ? 'text-gray-400' : ''
                  ]"
                  class="w-full text-center text-xs uppercase rounded py-1 px-0.5 border border-gray-200 focus:border-paper-primary focus:ring-1 focus:ring-paper-primary transition-colors"
                >
                  <option value="">-</option>
                  <!-- Escalas Cadastradas -->
                  <optgroup v-if="sortedEscalas.length > 0" label="Escalas Cadastradas">
                    <option v-for="e in sortedEscalas" :key="e.id" :value="e.sigla">
                      {{ e.sigla }}{{ e.descricao ? ' - ' + e.descricao : '' }}
                    </option>
                  </optgroup>
                  <!-- Legendas / Turnos Gerais (ex: M, T, MT, D, N, etc.) -->
                  <optgroup v-if="sortedLegendasModalDiaria.length > 0" label="Legendas / Turnos Gerais">
                    <option v-for="l in sortedLegendasModalDiaria" :key="'leg-' + l.id" :value="l.sigla">
                      {{ l.sigla }}{{ l.descricao ? ' - ' + l.descricao : '' }}
                    </option>
                  </optgroup>
                  <!-- Legendas de Folgas / Afastamentos -->
                  <optgroup label="Folgas e Afastamentos">
                    <option v-if="!sortedEscalas.some(e => (e.sigla || '').toUpperCase() === 'ABONO')" value="ABONO">ABONO - Abono (Carga Horária do Dia)</option>
                    <option value="A">A - Afastamento</option>
                    <option value="F">F - Folga</option>
                    <option value="FE">FE - Férias</option>
                    <option value="FJ">FJ - Falta Justificada</option>
                    <option value="FR">FR - Feriado</option>
                    <option value="LM">LM - Licença Médica</option>
                    <option value="LP">LP - Licença Prêmio</option>
                  </optgroup>
                  <!-- Fallback caso a sigla gravada não conste nas listas acima -->
                  <option
                    v-if="d.legenda_sigla && !allModalSiglasDiariaMap.has(d.legenda_sigla.trim().toUpperCase())"
                    :value="d.legenda_sigla"
                  >
                    {{ d.legenda_sigla }}
                  </option>
                </select>
                <!-- Exibição de outros locais/postos alocados no mesmo dia -->
                <div v-if="getOutrasAlocacoesDiaModal(d.dia).length > 0" class="mt-1 space-y-0.5">
                  <div
                    v-for="(oa, oaIdx) in getOutrasAlocacoesDiaModal(d.dia)"
                    :key="oaIdx"
                    class="px-1 py-0.5 rounded bg-teal-50 border border-dashed border-teal-400 text-teal-900 text-[9px] font-bold truncate"
                    :title="`Alocado também em: ${oa.unidade_nome} (${oa.sigla})`"
                  >
                    ⚡ {{ oa.sigla }} · {{ oa.posto_nome || oa.unidade_nome }}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Observações -->
          <div class="form-group mb-0">
            <label class="form-label">Observações</label>
            <textarea 
              v-model="criarForm.observacao" 
              rows="2" 
              :disabled="isGradeBloqueada"
              :class="[isGradeBloqueada ? 'bg-gray-50 cursor-not-allowed' : '']"
              placeholder="Anotações sobre plantões, trocas ou orientações da chefia..."
              class="form-control text-sm"
            ></textarea>
          </div>
        </div>

        <!-- Modal Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex justify-between items-center gap-3 shrink-0">
          <div>
            <span v-if="isGradePublicada" class="text-xs font-bold text-emerald-800 bg-emerald-50 border border-emerald-200 px-3 py-1.5 rounded-lg inline-flex items-center gap-1.5">
              🔒 Escala Publicada (Definitiva)
            </span>
          </div>
          <div class="flex items-center gap-3">
            <button 
              type="button" 
              @click="closeCriarModal" 
              class="px-4 py-2 text-sm text-paper-text hover:bg-gray-200 rounded-lg transition-colors cursor-pointer"
            >
              {{ isGradeBloqueada ? 'Fechar' : 'Cancelar' }}
            </button>
            <button 
              v-if="!isGradeBloqueada"
              type="button" 
              @click="saveCriarGrade" 
              :disabled="saving" 
              class="bg-paper-primary hover:bg-paper-primary-hover text-white px-5 py-2 rounded-lg text-sm font-medium transition-colors shadow-sm cursor-pointer"
            >
              {{ saving ? 'Salvando...' : 'Salvar Escala' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================ -->
    <!-- MODAL 2: COPIAR ESCALA ENTRE MESES / COLABORADORES -->
    <!-- ============================================================ -->
    <div v-if="showCopiarModal" class="fixed inset-0 bg-black/50 backdrop-blur-xs flex items-center justify-center z-50 p-4 transition-all">
      <div class="bg-white rounded-xl shadow-2xl w-full max-w-4xl overflow-hidden flex flex-col transform transition-all max-h-[90vh]">
        <!-- Header -->
        <div class="px-6 py-4 border-b border-gray-200 flex justify-between items-center bg-paper-sidebar text-white">
          <div>
            <h3 class="text-lg font-bold">Copiar Escala Mensal</h3>
            <p class="text-xs text-blue-200">
              Copie escalas dos colaboradores filtrados para o mês seguinte (mantendo cada colaborador no seu posto de serviço)
            </p>
          </div>
          <button @click="closeCopiarModal" class="text-white hover:text-gray-300 text-xl font-bold p-1 cursor-pointer">&times;</button>
        </div>

        <!-- Body -->
        <div class="p-6 space-y-4 overflow-y-auto">
          <div v-if="copiarError" class="bg-paper-danger/10 text-paper-danger p-3 rounded-lg text-sm">
            {{ copiarError }}
          </div>

          <!-- Período e Unidade: Origem e Destino -->
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <!-- Origem -->
            <div class="p-3.5 bg-blue-50/70 rounded-xl border border-blue-200/70 space-y-2.5">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold uppercase text-paper-primary tracking-wider flex items-center gap-1.5">
                  <span>📅 Origem (De onde copiar)</span>
                </span>
                <span class="text-[11px] text-paper-primary font-semibold">
                  {{ mesesNomes[copiarForm.source_mes - 1] }} / {{ copiarForm.source_ano }}
                </span>
              </div>
              <div class="grid grid-cols-2 gap-2">
                <div>
                  <label class="form-label text-[11px] mb-1">Mês Origem</label>
                  <select v-model="copiarForm.source_mes" @change="carregarFuncionariosDestinoComGrade" class="form-control text-xs py-1.5">
                    <option v-for="(nome, idx) in mesesNomes" :key="idx + 1" :value="idx + 1">{{ nome }}</option>
                  </select>
                </div>
                <div>
                  <label class="form-label text-[11px] mb-1">Ano Origem</label>
                  <select v-model="copiarForm.source_ano" @change="carregarFuncionariosDestinoComGrade" class="form-control text-xs py-1.5">
                    <option v-for="ano in anosDisponiveis" :key="ano" :value="ano">{{ ano }}</option>
                  </select>
                </div>
              </div>
              <div>
                <label class="form-label text-[11px] mb-1">Unidade Origem</label>
                <select v-model="copiarForm.source_unidade_id" :disabled="isSingleUnitScopedManager" class="form-control text-xs py-1.5 disabled:bg-gray-100 disabled:text-gray-700">
                  <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">{{ u.nome }} {{ u.sigla ? `(${u.sigla})` : '' }}</option>
                </select>
              </div>
            </div>

            <!-- Destino -->
            <div class="p-3.5 bg-emerald-50/70 rounded-xl border border-emerald-200/70 space-y-2.5">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold uppercase text-emerald-800 tracking-wider flex items-center gap-1.5">
                  <span>🎯 Destino (Para qual mês aplicar)</span>
                </span>
                <span class="text-[11px] text-emerald-800 font-semibold">
                  {{ mesesNomes[copiarForm.target_mes - 1] }} / {{ copiarForm.target_ano }}
                </span>
              </div>
              <div class="grid grid-cols-2 gap-2">
                <div>
                  <label class="form-label text-[11px] mb-1">Mês Alvo</label>
                  <select v-model="copiarForm.target_mes" class="form-control text-xs py-1.5">
                    <option v-for="(nome, idx) in mesesNomes" :key="idx + 1" :value="idx + 1">{{ nome }}</option>
                  </select>
                </div>
                <div>
                  <label class="form-label text-[11px] mb-1">Ano Alvo</label>
                  <select v-model="copiarForm.target_ano" class="form-control text-xs py-1.5">
                    <option v-for="ano in anosDisponiveis" :key="ano" :value="ano">{{ ano }}</option>
                  </select>
                </div>
              </div>
              <div class="grid grid-cols-2 gap-2">
                <div>
                  <label class="form-label text-[11px] mb-1">Unidade Alvo</label>
                  <select v-model="copiarForm.target_unidade_id" :disabled="isSingleUnitScopedManager" class="form-control text-xs py-1.5 disabled:bg-gray-100 disabled:text-gray-700">
                    <option v-for="u in unidadesDisponiveis" :key="u.id" :value="u.id">{{ u.nome }} {{ u.sigla ? `(${u.sigla})` : '' }}</option>
                  </select>
                </div>
                <div>
                  <label class="form-label text-[11px] mb-1">Posto de Serviço</label>
                  <select v-model="copiarForm.target_posto_id" class="form-control text-xs py-1.5">
                    <option :value="null">Geral (Manter de Cada Um)</option>
                    <option v-for="p in postosDaUnidadeAlvo" :key="p.id" :value="p.id">
                      {{ p.nome }}
                    </option>
                  </select>
                </div>
              </div>
            </div>
          </div>

          <!-- Aviso de Alinhamento Inteligente por Dia da Semana -->
          <div class="p-3 bg-indigo-50/80 border border-indigo-200 rounded-xl text-xs text-indigo-900 flex items-start gap-2">
            <CalendarDaysIcon class="h-4 w-4 text-indigo-600 shrink-0 mt-0.5" />
            <div>
              <span class="font-bold">Alinhamento automático por dia da semana:</span>
              <span class="ml-1">{{ resumoAlinhamentoCopia }}</span>
            </div>
          </div>

          <!-- Modos de seleção e filtros rápidos -->
          <div class="p-3 bg-gray-50 rounded-xl border border-gray-200 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-xs font-bold uppercase text-gray-700 tracking-wider">
                Colaboradores para Cópia (De Colaborador para o Mesmo Colaborador)
              </span>
              <div class="flex items-center gap-2">
                <button
                  type="button"
                  @click="selecionarTodosFiltradosOrigem"
                  class="text-xs px-2.5 py-1 bg-white border border-gray-300 hover:bg-gray-100 rounded-md font-semibold text-paper-sidebar shadow-2xs"
                  title="Selecionar todos os colaboradores filtrados da escala"
                >
                  ✓ Selecionar Todos
                </button>
                <button
                  type="button"
                  @click="copiarForm.source_func_ids = []"
                  class="text-xs px-2.5 py-1 bg-white border border-gray-300 hover:bg-gray-100 rounded-md font-semibold text-gray-600 shadow-2xs"
                  title="Desmarcar todos para escolher de um por um"
                >
                  ✕ De um por um (Limpar)
                </button>
              </div>
            </div>

            <!-- Pesquisa de colaborador -->
            <div class="relative">
              <div class="absolute inset-y-0 left-0 pl-2.5 flex items-center pointer-events-none text-gray-400">
                <MagnifyingGlassIcon class="h-4 w-4" />
              </div>
              <input
                v-model="searchDestinoNome"
                type="text"
                placeholder="Filtrar colaboradores por nome, matrícula, cargo ou posto..."
                class="form-control pl-8.5 pr-8 text-xs py-1.5 bg-white"
              />
              <button
                v-if="searchDestinoNome"
                type="button"
                @click="searchDestinoNome = ''"
                class="absolute inset-y-0 right-0 pr-2.5 flex items-center text-gray-400 hover:text-gray-600"
                title="Limpar pesquisa"
              >
                <XMarkIcon class="h-4 w-4" />
              </button>
            </div>

            <!-- Lista de Colaboradores com Status no Mês Destino -->
            <div class="border border-gray-200 rounded-lg bg-white overflow-hidden shadow-2xs">
              <div class="bg-gray-100/80 border-b border-gray-200 px-3 py-2 flex items-center justify-between text-xs font-semibold text-gray-700">
                <label class="flex items-center gap-2 cursor-pointer select-none">
                  <input
                    type="checkbox"
                    :checked="allOrigemFiltradosSelected"
                    @change="toggleSelectAllOrigem"
                    class="rounded text-paper-primary focus:ring-paper-primary h-4 w-4 cursor-pointer"
                  />
                  <span>{{ searchDestinoNome ? 'Selecionar filtrados na lista' : 'Todos os colaboradores com escala na origem' }}</span>
                </label>
                <span class="text-[11px] text-paper-primary font-bold">
                  {{ copiarForm.source_func_ids.length }} de {{ listaOrigemFiltradaParaCopia.length }} selecionado(s)
                </span>
              </div>

              <div class="max-h-60 overflow-y-auto p-2 space-y-1 divide-y divide-gray-100">
                <div v-if="loadingTargetGrades" class="text-center py-6 text-xs text-gray-400 flex items-center justify-center gap-2">
                  <div class="animate-spin rounded-full h-4 w-4 border-b-2 border-paper-primary"></div>
                  <span>Verificando situação das escalas para {{ mesesNomes[copiarForm.target_mes - 1] }}/{{ copiarForm.target_ano }}...</span>
                </div>
                <div v-else-if="listaOrigemFiltradaParaCopia.length === 0" class="text-center py-6 text-xs text-gray-500">
                  <p class="font-medium text-gray-700">Nenhum colaborador com escala pronta na origem encontrado com os filtros atuais.</p>
                  <p class="text-[11px] text-gray-400 mt-1">Verifique os filtros da tela ou mude a Unidade/Mês de origem.</p>
                </div>
                <label 
                  v-else
                  v-for="f in listaOrigemFiltradaParaCopia" 
                  :key="f.funcionario_id" 
                  class="flex items-center justify-between p-2 hover:bg-gray-50 rounded cursor-pointer text-xs transition-colors"
                  :class="{ 'opacity-60 bg-gray-50': targetFuncionariosComGrade.has(Number(f.funcionario_id)) }"
                >
                  <div class="flex items-center gap-2.5">
                    <input 
                      type="checkbox" 
                      :value="f.funcionario_id" 
                      v-model="copiarForm.source_func_ids" 
                      class="rounded text-paper-primary focus:ring-paper-primary h-4 w-4 cursor-pointer"
                    />
                    <div>
                      <div class="font-semibold text-gray-900 flex items-center gap-1.5">
                        <span>{{ f.nome }}</span>
                        <span class="text-[11px] font-normal text-gray-500">({{ f.matricula }})</span>
                      </div>
                      <div class="text-[11px] text-gray-500 flex items-center gap-2 mt-0.5">
                        <span class="font-medium text-paper-sidebar">{{ f.cargo || '-' }}</span>
                        <span>•</span>
                        <span>Posto: <strong class="text-gray-700">{{ f.posto_nome || 'Geral' }}</strong></span>
                      </div>
                    </div>
                  </div>

                  <!-- Badge de status no mês destino -->
                  <div>
                    <span 
                      v-if="targetFuncionariosComGrade.has(Number(f.funcionario_id))"
                      class="px-2 py-0.5 text-[10px] font-semibold bg-amber-100 text-amber-800 border border-amber-200 rounded-full"
                      title="Este colaborador já possui escala no mês de destino (será substituída ao copiar)"
                    >
                      Já tem escala em {{ mesesNomes[copiarForm.target_mes - 1] }}
                    </span>
                    <span 
                      v-else
                      class="px-2 py-0.5 text-[10px] font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200 rounded-full"
                    >
                      Disponível para copiar
                    </span>
                  </div>
                </label>
              </div>
            </div>

            <div class="flex items-center justify-between text-[11px] text-gray-500 px-1">
              <span>
                {{ copiarForm.source_func_ids.length }} colaborador(es) selecionado(s) para copiar de 
                <strong>{{ mesesNomes[copiarForm.source_mes - 1] }}/{{ copiarForm.source_ano }}</strong> 
                para 
                <strong>{{ mesesNomes[copiarForm.target_mes - 1] }}/{{ copiarForm.target_ano }}</strong>.
              </span>
              <button 
                v-if="copiarForm.source_func_ids.length > 0" 
                type="button" 
                @click="copiarForm.source_func_ids = []"
                class="text-red-600 hover:underline font-medium"
              >
                Limpar seleção
              </button>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex justify-between items-center">
          <div class="text-xs text-gray-600 flex items-center gap-1.5">
            <span class="text-amber-500 font-bold">ℹ️</span>
            <span>A cópia mantém o mesmo posto. <strong>Férias, feriados e afastamentos não são copiados</strong>, sendo respeitadas as folgas e o calendário do mês de destino.</span>
          </div>
          <div class="flex items-center gap-3">
            <button 
              type="button" 
              @click="closeCopiarModal" 
              class="px-4 py-2 text-sm text-paper-text hover:bg-gray-200 rounded-lg transition-colors cursor-pointer"
            >
              Cancelar
            </button>
            <button 
              type="button" 
              @click="executeCopiarGrade" 
              :disabled="copiando || copiarForm.source_func_ids.length === 0" 
              class="bg-paper-primary hover:bg-paper-primary-hover text-white px-5 py-2 rounded-lg text-sm font-semibold transition-colors shadow-sm disabled:opacity-50 flex items-center gap-2 cursor-pointer"
            >
              <DocumentDuplicateIcon class="h-4 w-4" />
              <span>{{ copiando ? 'Copiando Escalas...' : `Copiar ${copiarForm.source_func_ids.length} Escala(s)` }}</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- MODAL 3: SELECIONAR DIAS PARA CÓDIGO/SIGLA -->
    <!-- ========================================== -->
    <div 
      v-if="showSelecionarDiasModal" 
      class="fixed inset-0 z-60 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
      @click.self="closeSelecionarDiasModal"
    >
      <div class="bg-white rounded-2xl shadow-2xl w-full max-w-2xl border border-gray-200 overflow-hidden transform transition-all my-8 animate-in fade-in zoom-in-95 duration-150">
        <!-- Header -->
        <div class="bg-paper-sidebar text-white px-6 py-4 flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <div class="p-2 bg-white/10 rounded-lg">
              <CalendarIcon class="h-5 w-5 text-paper-primary" />
            </div>
            <div>
              <h3 class="font-bold text-base">Selecionar Dias para Preenchimento</h3>
              <p class="text-xs text-gray-300">
                Mês de {{ mesesNomes[criarForm.mes - 1] }} / {{ criarForm.ano }} · Escala Selecionada: <span class="text-amber-300 font-bold font-mono bg-white/10 px-1.5 py-0.5 rounded">{{ quickFillSigla }}</span>
              </p>
            </div>
          </div>
          <button 
            @click="closeSelecionarDiasModal" 
            class="text-gray-300 hover:text-white p-1 rounded-lg hover:bg-white/10 transition-colors"
          >
            <XMarkIcon class="h-5 w-5" />
          </button>
        </div>

        <!-- Body -->
        <div class="p-6 space-y-5">
          <!-- Atalhos rápidos de seleção -->
          <div class="flex flex-wrap items-center justify-between gap-2 p-3 bg-gray-50 rounded-xl border border-gray-200">
            <span class="text-xs font-semibold text-gray-700 uppercase">Seleção Rápida:</span>
            <div class="flex flex-wrap items-center gap-1.5">
              <button 
                type="button" 
                @click="selectAllDiasModal"
                class="px-2.5 py-1 text-xs font-medium bg-white border border-gray-300 rounded hover:bg-gray-100 transition-colors"
              >
                Todos os Dias (1 a {{ totalDiasMesCriar }})
              </button>
              <button 
                type="button" 
                @click="selectWeekdaysModal"
                class="px-2.5 py-1 text-xs font-medium bg-blue-50 text-blue-700 border border-blue-200 rounded hover:bg-blue-100 transition-colors"
              >
                Dias Úteis (Seg-Sex)
              </button>
              <button 
                type="button" 
                @click="selectWeekendsModal"
                class="px-2.5 py-1 text-xs font-medium bg-purple-50 text-purple-700 border border-purple-200 rounded hover:bg-purple-100 transition-colors"
              >
                Fins de Semana (Sáb-Dom)
              </button>
              <button 
                type="button" 
                @click="clearSelectionModal"
                class="px-2.5 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50 border border-transparent hover:border-rose-200 rounded transition-colors"
              >
                Limpar Seleção
              </button>
            </div>
          </div>

          <!-- Grade de Dias Interativa -->
          <div>
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs font-bold uppercase text-paper-sidebar">Clique nos dias desejados para marcar/desmarcar:</span>
              <span class="text-xs font-bold text-paper-primary">
                {{ selectedDiasParaPreenchimento.length }} dia(s) selecionado(s)
              </span>
            </div>

            <div class="grid grid-cols-4 sm:grid-cols-7 gap-2">
              <button 
                type="button"
                v-for="d in totalDiasMesCriar" 
                :key="d"
                :disabled="isDiaFeriasColaborador(d)"
                @click="toggleDiaSelecao(d)"
                class="p-2 rounded-xl border text-center transition-all flex flex-col items-center justify-center relative select-none"
                :class="[
                  isDiaFeriasColaborador(d)
                    ? 'bg-rose-50 border-rose-300 text-rose-800 cursor-not-allowed opacity-85'
                    : (selectedDiasParaPreenchimento.includes(d)
                        ? 'bg-paper-primary text-white border-paper-primary shadow-sm scale-[1.02] ring-2 ring-paper-primary/30 font-bold cursor-pointer'
                        : (isWeekendInMes(d, criarForm.mes, criarForm.ano)
                            ? 'bg-gray-100 border-gray-200 text-gray-700 hover:bg-gray-200/80 cursor-pointer'
                            : 'bg-white border-gray-200 text-gray-800 hover:bg-blue-50/50 hover:border-blue-300 cursor-pointer'))
                ]"
                :title="isDiaFeriasColaborador(d) ? 'Dia de férias cadastrado (bloqueado)' : ''"
              >
                <!-- Badge de Feriado Oficial se houver -->
                <span 
                  v-if="feriadosOficiaisMesCriarSet.has(d)" 
                  class="absolute top-1 right-1 w-2 h-2 rounded-full bg-rose-500"
                  :title="`Feriado: ${feriadosOficiaisMesCriarMap[d]}`"
                ></span>

                <span class="text-base font-extrabold font-mono">{{ d }}</span>
                <span 
                  class="text-[10px] uppercase font-semibold"
                  :class="selectedDiasParaPreenchimento.includes(d) ? 'text-white/90' : 'text-gray-500'"
                >
                  {{ getDiaSemanaSiglaMes(d, criarForm.mes, criarForm.ano) }}
                </span>

                <!-- Sigla atual no dia -->
                <span 
                  v-if="criarDias[d - 1]?.legenda_sigla" 
                  class="mt-1 text-[9px] px-1 rounded truncate max-w-[45px]"
                  :class="selectedDiasParaPreenchimento.includes(d) ? 'bg-white/20 text-white' : 'bg-gray-200 text-gray-700 font-mono'"
                >
                  {{ criarDias[d - 1].legenda_sigla }}
                </span>
              </button>
            </div>
          </div>

          <!-- Dica/Resumo -->
          <div class="text-xs text-gray-500 bg-blue-50/60 p-3 rounded-lg border border-blue-100 flex items-start gap-2">
            <span class="text-blue-600 font-bold">ℹ️</span>
            <span>
              Ao confirmar, o código <b class="text-paper-sidebar">{{ quickFillSigla }}</b> será aplicado em todos os <b>{{ selectedDiasParaPreenchimento.length }}</b> dia(s) selecionados acima. Os demais dias permanecerão inalterados.
            </span>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex items-center justify-between">
          <div class="text-xs text-gray-500">
            Total selecionado: <b>{{ selectedDiasParaPreenchimento.length }}</b> de {{ totalDiasMesCriar }} dias
          </div>
          <div class="flex items-center gap-3">
            <button 
              type="button" 
              @click="closeSelecionarDiasModal" 
              class="px-4 py-2 text-sm text-paper-text hover:bg-gray-200 rounded-lg transition-colors cursor-pointer"
            >
              Cancelar
            </button>
            <button 
              type="button" 
              @click="aplicarEscalaDiasSelecionados" 
              :disabled="selectedDiasParaPreenchimento.length === 0"
              class="bg-paper-primary hover:bg-paper-primary-hover text-white px-5 py-2 rounded-lg text-sm font-semibold transition-colors shadow-sm disabled:opacity-50 flex items-center gap-2 cursor-pointer"
            >
              <CheckCircleIcon class="h-4 w-4" />
              <span>Aplicar aos {{ selectedDiasParaPreenchimento.length }} Dias</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- ================================================================ -->
    <!-- MODAL 4: PAINEL DE CONFERÊNCIA DA UNIDADE & CONTROLE DE LOTE 5.3 -->
    <!-- ================================================================ -->
    <div 
      v-if="showLoteModal" 
      class="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
      @click.self="showLoteModal = false"
    >
      <div class="bg-white rounded-2xl shadow-2xl w-full max-w-4xl border border-gray-200 overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
        <!-- Header -->
        <div class="bg-paper-sidebar text-white px-6 py-4 flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="p-2 bg-white/10 rounded-xl">
              <ArrowUpCircleIcon class="h-6 w-6 text-amber-300" />
            </div>
            <div>
              <h3 class="font-bold text-base">
                {{
                  loteModalTipo === 'REVISAO'
                    ? 'Enviar Lote para Revisão da Chefia'
                    : (loteModalTipo === 'DIVGP'
                        ? 'Encaminhar Lote à DIVGP'
                        : 'Publicar Lote da Unidade')
                }}
              </h3>
              <p class="text-xs text-blue-200">
                Unidade: <b>{{ getUnidadeNomeDisplay() }}</b> · Competência: <b>{{ mesesNomes[selectedMes - 1] }} / {{ selectedAno }}</b>
              </p>
              <div v-if="activeFiltersList.length > 0" class="flex flex-wrap items-center gap-1.5 mt-1.5">
                <span class="text-[10px] font-bold uppercase text-blue-200">Filtros aplicados:</span>
                <span
                  v-for="(f, fIdx) in activeFiltersList"
                  :key="`lote-f-${fIdx}`"
                  class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10.5px] font-medium bg-white/15 text-white border border-white/20"
                >
                  <span class="text-blue-200 text-[9.5px] font-bold uppercase">{{ f.label }}:</span>
                  <span class="font-semibold text-amber-300">{{ f.value }}</span>
                </span>
              </div>
            </div>
          </div>
          <button @click="showLoteModal = false" class="text-gray-300 hover:text-white p-1 rounded-lg hover:bg-white/10 cursor-pointer">
            <XMarkIcon class="h-5 w-5" />
          </button>
        </div>

        <!-- Body -->
        <div class="p-6 space-y-5 max-h-[78vh] overflow-y-auto">
          <div v-if="loadingResumoLote" class="py-12 text-center text-gray-500">
            <div class="w-8 h-8 border-4 border-paper-primary border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
            <span>Consolidando resumo do lote da unidade...</span>
          </div>

          <template v-else-if="resumoLoteData">
            <!-- Erro de execução se houver -->
            <div v-if="loteError" class="p-3.5 bg-rose-50 border border-rose-300 text-rose-800 rounded-xl text-xs font-medium flex items-start gap-2">
              <span class="text-base">⚠️</span>
              <span>{{ loteError }}</span>
            </div>

            <!-- Resumo de Indicadores do Lote -->
            <div>
              <div class="flex items-center justify-between mb-2">
                <h4 class="text-xs font-bold uppercase text-paper-sidebar tracking-wider">
                  📋 Resumo do Lote da Unidade
                </h4>
                <span 
                  class="px-2.5 py-0.5 rounded-full text-[11px] font-bold"
                  :class="isModoPostoInformativo ? (((resumoLoteData.total_todas_divergencias_ch ?? 0) > 0 || (resumoLoteData.total_sem_escala ?? 0) > 0) ? 'bg-amber-100 text-amber-900 border border-amber-300' : 'bg-emerald-100 text-emerald-800 border border-emerald-300') : (resumoLoteData.lote_completo ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' : (resumoLoteData.total_pendencias_impeditivas > 0 ? 'bg-rose-100 text-rose-800 border border-rose-300' : 'bg-amber-100 text-amber-800 border border-amber-300'))"
                >
                  {{ isModoPostoInformativo ? (((resumoLoteData.total_todas_divergencias_ch ?? 0) > 0 || (resumoLoteData.total_sem_escala ?? 0) > 0) ? '⚠️ Alerta: Divergência de Carga Horária (Informativo)' : '✓ Posto 100% Conferido') : (resumoLoteData.lote_completo ? '✓ Lote 100% Conferido' : (resumoLoteData.total_pendencias_impeditivas > 0 ? '🚫 Possui Pendências Impeditivas' : '⚠️ Possui Alertas / Escalas Pendentes')) }}
                </span>
              </div>

              <div class="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2.5">
                <!-- 1. Total de Colaboradores -->
                <div class="p-3 rounded-xl border border-gray-200 bg-gray-50">
                  <p class="text-[10px] font-bold uppercase text-gray-500 leading-tight">1. Total de Colaboradores</p>
                  <p class="text-xl font-black text-gray-900 mt-1">{{ resumoLoteData.total_colaboradores }}</p>
                  <p class="text-[10px] text-gray-500">Lotados na unidade</p>
                </div>

                <!-- 2. Quantidade de Escalas Preenchidas -->
                <div class="p-3 rounded-xl border border-emerald-200 bg-emerald-50/50">
                  <p class="text-[10px] font-bold uppercase text-emerald-800 leading-tight">2. Escalas Preenchidas</p>
                  <p class="text-xl font-black text-emerald-900 mt-1">{{ resumoLoteData.total_escalas_preenchidas ?? (resumoLoteData.total_colaboradores - resumoLoteData.total_sem_escala) }}</p>
                  <p class="text-[10px] text-emerald-700">{{ resumoLoteData.total_prontas_envio }} prontas · {{ resumoLoteData.total_publicadas }} pub.</p>
                </div>

                <!-- 3. Escalas Pendentes -->
                <div class="p-3 rounded-xl border" :class="(resumoLoteData.total_escalas_pendentes ?? resumoLoteData.total_sem_escala) > 0 ? 'border-amber-300 bg-amber-50' : 'border-gray-200 bg-gray-50'">
                  <p class="text-[10px] font-bold uppercase leading-tight" :class="(resumoLoteData.total_escalas_pendentes ?? resumoLoteData.total_sem_escala) > 0 ? 'text-amber-800' : 'text-gray-500'">3. Escalas Pendentes</p>
                  <p class="text-xl font-black mt-1" :class="(resumoLoteData.total_escalas_pendentes ?? resumoLoteData.total_sem_escala) > 0 ? 'text-amber-900' : 'text-gray-700'">
                    {{ resumoLoteData.total_escalas_pendentes ?? resumoLoteData.total_sem_escala }}
                  </p>
                  <p class="text-[10px]" :class="(resumoLoteData.total_escalas_pendentes ?? resumoLoteData.total_sem_escala) > 0 ? 'text-amber-700' : 'text-gray-500'">Sem escala / turnos</p>
                </div>

                <!-- 4. Colaboradores com Férias -->
                <div class="p-3 rounded-xl border border-blue-200 bg-blue-50/50">
                  <p class="text-[10px] font-bold uppercase text-blue-800 leading-tight">4. Colab. com Férias</p>
                  <p class="text-xl font-black text-blue-900 mt-1">{{ resumoLoteData.total_colaboradores_ferias ?? 0 }}</p>
                  <p class="text-[10px] text-blue-700">Bloqueio FE ativo</p>
                </div>

                <!-- 5. Colaboradores com Divergência de Carga Horária -->
                <div class="p-3 rounded-xl border" :class="(resumoLoteData.total_todas_divergencias_ch ?? resumoLoteData.total_divergentes_ch) > 0 ? 'border-orange-300 bg-orange-50' : 'border-gray-200 bg-gray-50'">
                  <p class="text-[10px] font-bold uppercase leading-tight" :class="(resumoLoteData.total_todas_divergencias_ch ?? resumoLoteData.total_divergentes_ch) > 0 ? 'text-orange-800' : 'text-gray-500'">5. Divergência de CH</p>
                  <p class="text-xl font-black mt-1" :class="(resumoLoteData.total_todas_divergencias_ch ?? resumoLoteData.total_divergentes_ch) > 0 ? 'text-orange-900' : 'text-gray-700'">
                    {{ resumoLoteData.total_todas_divergencias_ch ?? resumoLoteData.total_divergentes_ch }}
                  </p>
                  <p class="text-[10px]" :class="isModoPostoInformativo ? 'text-amber-800 font-semibold' : (resumoLoteData.total_divergentes_ch > 0 ? 'text-rose-700 font-semibold' : 'text-gray-500')">
                    {{ isModoPostoInformativo ? '⚠️ Alerta informativo' : `${resumoLoteData.total_divergentes_ch} sem justif.` }}
                  </p>
                </div>

                <!-- 6. Pendências de Revisão -->
                <div class="p-3 rounded-xl border" :class="(resumoLoteData.total_pendencias_revisao ?? 0) > 0 ? 'border-purple-300 bg-purple-50/60' : 'border-gray-200 bg-gray-50'">
                  <p class="text-[10px] font-bold uppercase leading-tight" :class="(resumoLoteData.total_pendencias_revisao ?? 0) > 0 ? 'text-purple-800' : 'text-gray-500'">6. Pend. de Revisão</p>
                  <p class="text-xl font-black mt-1" :class="(resumoLoteData.total_pendencias_revisao ?? 0) > 0 ? 'text-purple-900' : 'text-gray-700'">
                    {{ resumoLoteData.total_pendencias_revisao ?? 0 }}
                  </p>
                  <p class="text-[10px] text-purple-700">{{ resumoLoteData.total_devolvidas }} devolvida(s)</p>
                </div>

                <!-- 7. Pendências Impeditivas -->
                <div class="p-3 rounded-xl border" :class="((resumoLoteData.total_pendencias_impeditivas ?? 0) > 0) ? 'border-rose-300 bg-rose-50' : 'border-emerald-200 bg-emerald-50/40'">
                  <p class="text-[10px] font-bold uppercase leading-tight" :class="((resumoLoteData.total_pendencias_impeditivas ?? 0) > 0) ? 'text-rose-800' : 'text-emerald-800'">7. Pend. Impeditivas</p>
                  <p class="text-xl font-black mt-1" :class="((resumoLoteData.total_pendencias_impeditivas ?? 0) > 0) ? 'text-rose-900' : 'text-emerald-900'">
                    {{ resumoLoteData.total_pendencias_impeditivas ?? 0 }}
                  </p>
                  <p class="text-[10px]" :class="((resumoLoteData.total_pendencias_impeditivas ?? 0) > 0) ? 'text-rose-700 font-semibold' : 'text-emerald-700'">
                    {{ (resumoLoteData.total_pendencias_impeditivas ?? 0) > 0 ? 'Bloqueiam envio' : (isModoPostoInformativo ? 'Sem bloqueio (Posto)' : 'Nenhum bloqueio') }}
                  </p>
                </div>
              </div>
            </div>

            <!-- Alerta Informativo para Supervisor de Posto -->
            <div v-if="isModoPostoInformativo" class="p-3.5 rounded-xl bg-amber-50 border border-amber-300 text-amber-950 text-xs flex items-start gap-2">
              <span class="text-base">⚠️</span>
              <span>
                <b>Alerta: Divergência de Carga Horária (Informativo no Posto):</b> Cargas horárias incompletas/parciais ou colaboradores ainda sem escala neste posto aparecem apenas como alerta informativo e <b>não impedem o envio</b> para revisão da Chefia da Unidade (exceto escalas sem Carga Horária mensal informada).
              </span>
            </div>

            <!-- Seção A: Pendências Impeditivas & Divergências de Carga Horária (Com Detalhamento 5.2) -->
            <div v-if="(resumoLoteData.pendencias_impeditivas && resumoLoteData.pendencias_impeditivas.length > 0) || (!isModoPostoInformativo && resumoLoteData.divergentes_ch.length > 0)" class="p-4 rounded-xl bg-rose-50 border border-rose-300 space-y-2.5">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2 text-rose-900 font-bold text-xs">
                  <span>🚫 Pendências Impeditivas ({{ (resumoLoteData.pendencias_impeditivas && resumoLoteData.pendencias_impeditivas.length) || resumoLoteData.divergentes_ch.length }}):</span>
                </div>
                <span class="text-[10.5px] font-bold px-2 py-0.5 rounded bg-rose-200/80 text-rose-900">Impede o envio sem correção</span>
              </div>
              <p class="text-xs text-rose-700">
                Informe a Carga Horária obrigatória nas escalas pendentes, corrija os turnos ou registre uma justificativa no campo "Observações" antes de enviar:
              </p>
              <div class="overflow-x-auto border border-rose-200 rounded-lg bg-white">
                <table class="w-full text-xs text-left">
                  <thead class="bg-rose-100/80 text-rose-950 font-bold text-[10.5px] uppercase">
                    <tr>
                      <th class="px-3 py-2">Colaborador</th>
                      <th class="px-3 py-2">Cargo</th>
                      <th class="px-3 py-2">Detalhamento da Divergência / Regra</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-rose-100">
                    <tr v-for="(item, idx) in (resumoLoteData.pendencias_impeditivas && resumoLoteData.pendencias_impeditivas.length > 0 ? resumoLoteData.pendencias_impeditivas : resumoLoteData.divergentes_ch)" :key="idx">
                      <td class="px-3 py-2 font-bold text-gray-900">{{ item.nome }} <span class="text-gray-500 font-normal">({{ item.matricula }})</span></td>
                      <td class="px-3 py-2 text-gray-700">{{ item.cargo }}</td>
                      <td class="px-3 py-2 text-rose-900">
                        <div class="font-semibold">{{ item.motivo }}</div>
                        <div v-if="item.detalhamento" class="text-[11px] text-gray-600 mt-0.5">{{ item.detalhamento }}</div>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <!-- Seção B: Detalhamento Completo de Divergências de Carga Horária (Incluindo Justificadas - 5.2) -->
            <div v-if="resumoLoteData.todas_divergencias_ch && resumoLoteData.todas_divergencias_ch.length > 0" class="p-4 rounded-xl bg-orange-50/70 border border-orange-200 space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-orange-950">
                  ⚖️ Detalhamento de Divergências de Carga Horária Calculada × Informada ({{ resumoLoteData.todas_divergencias_ch.length }})
                </span>
                <span class="text-[11px] text-orange-800">5.2 Apresentação detalhada de carga horária</span>
              </div>
              <div class="overflow-x-auto border border-orange-200 rounded-lg bg-white max-h-44">
                <table class="w-full text-xs text-left">
                  <thead class="bg-orange-100/70 text-orange-950 font-bold text-[10.5px] uppercase">
                    <tr>
                      <th class="px-3 py-1.5">Colaborador</th>
                      <th class="px-3 py-1.5 text-center">Calculada / Informada</th>
                      <th class="px-3 py-1.5">Detalhamento</th>
                      <th class="px-3 py-1.5 text-center">Situação</th>
                    </tr>
                  </thead>
                  <tbody class="divide-y divide-orange-100">
                    <tr v-for="div in resumoLoteData.todas_divergencias_ch" :key="div.funcionario_id">
                      <td class="px-3 py-1.5 font-semibold text-gray-900">{{ div.nome }} <span class="text-gray-500 font-normal">({{ div.matricula }})</span></td>
                      <td class="px-3 py-1.5 text-center font-mono font-bold">{{ div.horas_planejadas }}h / {{ div.horas_contratuais }}h</td>
                      <td class="px-3 py-1.5 text-[11px] text-gray-700">{{ div.detalhamento || div.motivo }}</td>
                      <td class="px-3 py-1.5 text-center">
                        <span 
                          class="px-2 py-0.5 rounded-full text-[10px] font-bold"
                          :class="isModoPostoInformativo ? 'bg-amber-100 text-amber-900 border border-amber-300' : (div.impeditiva ? 'bg-rose-100 text-rose-800 border border-rose-300' : 'bg-blue-100 text-blue-800 border border-blue-300')"
                        >
                          {{ isModoPostoInformativo ? '⚠️ Alerta: Divergência de CH' : (div.impeditiva ? '🚫 Impeditiva' : '✓ Justificada') }}
                        </span>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>

            <!-- Seção C: Escalas Pendentes / Incompletas (5.2 Alerta antes do envio) -->
            <div v-if="resumoLoteData.sem_escala.length > 0 || (resumoLoteData.escalas_incompletas && resumoLoteData.escalas_incompletas.length > 0)" class="p-4 rounded-xl bg-amber-50 border border-amber-300 space-y-2.5">
              <div v-if="resumoLoteData.sem_escala.length > 0" class="space-y-1.5">
                <div class="flex items-center gap-2 text-amber-900 font-bold text-xs">
                  <span>⚠️ Escalas Pendentes — {{ resumoLoteData.sem_escala.length }} colaborador(es) sem escala preenchida na unidade:</span>
                </div>
                <ul class="text-xs text-amber-900 space-y-1 max-h-32 overflow-y-auto pl-4 list-disc">
                  <li v-for="s in resumoLoteData.sem_escala" :key="s.funcionario_id">
                    <b>{{ s.nome }}</b> (SIAPE: {{ s.matricula }} · {{ s.cargo }}) — <i>{{ s.motivo }}</i>
                  </li>
                </ul>
              </div>

              <div v-if="resumoLoteData.escalas_incompletas && resumoLoteData.escalas_incompletas.length > 0" class="space-y-1.5 pt-2 border-t border-amber-200/80">
                <div class="flex items-center gap-2 text-amber-900 font-bold text-xs">
                  <span>📅 Alerta de Escalas com Dias em Branco ({{ resumoLoteData.escalas_incompletas.length }}):</span>
                </div>
                <ul class="text-xs text-amber-900 space-y-1 max-h-28 overflow-y-auto pl-4 list-disc">
                  <li v-for="inc in resumoLoteData.escalas_incompletas" :key="inc.funcionario_id">
                    <b>{{ inc.nome }}</b> ({{ inc.matricula }} · {{ inc.cargo }}) — <i>{{ inc.motivo }}</i>
                  </li>
                </ul>
              </div>

              <label v-if="resumoLoteData.sem_escala.length > 0 && !loteApenasCorretas && !isModoPostoInformativo" class="flex items-start gap-2 pt-2 border-t border-amber-200 text-xs font-semibold text-amber-950 cursor-pointer select-none">
                <input 
                  type="checkbox" 
                  v-model="loteForcarIncompleto" 
                  class="mt-0.5 rounded text-amber-600 focus:ring-amber-500 h-4 w-4 border-amber-400 cursor-pointer"
                />
                <span>
                  Estou ciente de que o lote possui escalas pendentes e desejo realizar o envio parcial das <b>{{ resumoLoteData.total_prontas_envio }}</b> escala(s) preenchida(s) mediante justificativa abaixo.
                </span>
              </label>
            </div>

            <!-- Seção D: Colaboradores com Férias e Pendências de Revisão (Lado a Lado) -->
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
              <!-- Colaboradores com Férias no Mês -->
              <div class="p-3.5 rounded-xl border border-blue-200 bg-blue-50/40 space-y-2">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-bold text-blue-950">🏖️ Colaboradores com Férias ({{ resumoLoteData.total_colaboradores_ferias ?? 0 }})</span>
                  <span class="text-[10px] text-blue-700 font-semibold">Bloqueio automático FE</span>
                </div>
                <div v-if="!resumoLoteData.colaboradores_ferias || resumoLoteData.colaboradores_ferias.length === 0" class="text-xs text-gray-500 italic">
                  Nenhum colaborador da unidade com férias vigentes neste mês.
                </div>
                <ul v-else class="text-xs text-blue-950 space-y-1 max-h-28 overflow-y-auto pl-4 list-disc">
                  <li v-for="cf in resumoLoteData.colaboradores_ferias" :key="cf.funcionario_id">
                    <b>{{ cf.nome }}</b> ({{ cf.matricula }}) — <span class="font-mono text-[11px]">{{ cf.periodos }}</span>
                  </li>
                </ul>
              </div>

              <!-- Pendências de Revisão -->
              <div class="p-3.5 rounded-xl border border-purple-200 bg-purple-50/40 space-y-2">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-bold text-purple-950">🔎 Pendências de Revisão ({{ resumoLoteData.total_pendencias_revisao ?? 0 }})</span>
                  <span class="text-[10px] text-purple-700 font-semibold">Etapas anteriores à DIVGP</span>
                </div>
                <div v-if="!resumoLoteData.pendencias_revisao || resumoLoteData.pendencias_revisao.length === 0" class="text-xs text-gray-500 italic">
                  Nenhuma escala pendente de revisão interna na unidade.
                </div>
                <ul v-else class="text-xs text-purple-950 space-y-1 max-h-28 overflow-y-auto pl-4 list-disc">
                  <li v-for="pr in resumoLoteData.pendencias_revisao" :key="pr.funcionario_id">
                    <b>{{ pr.nome }}</b> ({{ pr.matricula }}) — <span class="text-purple-800 font-medium">{{ pr.etapa }}</span>
                    <span v-if="pr.justificativa_devolucao" class="text-rose-700 block text-[10.5px]">↳ Motivo: {{ pr.justificativa_devolucao }}</span>
                  </li>
                </ul>
              </div>
            </div>

            <!-- Opção de Envio Seletivo: Somente as Escalas Corretas -->
            <div
              v-if="podeUsarApenasCorretas"
              class="p-4 rounded-xl border-2 transition-colors space-y-2.5"
              :class="loteApenasCorretas ? 'bg-emerald-50 border-emerald-400 shadow-xs' : 'bg-indigo-50/70 border-indigo-200'"
            >
              <label class="flex items-start gap-2.5 cursor-pointer select-none">
                <input
                  type="checkbox"
                  v-model="loteApenasCorretas"
                  class="mt-0.5 rounded text-emerald-600 focus:ring-emerald-500 h-4 w-4 border-emerald-400 cursor-pointer"
                />
                <div class="space-y-0.5">
                  <span class="text-xs font-extrabold text-gray-900 block">
                    ✅ Enviar somente as escalas corretas ({{ qtdProntasEnvioModal }} colaborador(es) pronto(s))
                  </span>
                  <span class="text-[11px] text-gray-700 block leading-relaxed">
                    Encaminha apenas as escalas sem divergências e sem pendências impeditivas. Os demais colaboradores (com divergência de carga horária, conflitos ou sem escala preenchida) permanecerão na unidade para correção e envio posterior.
                  </span>
                </div>
              </label>

              <div v-if="loteApenasCorretas && prontasEnvioModalLista.length > 0" class="pt-2 border-t border-emerald-200 space-y-1">
                <p class="text-[10.5px] font-bold uppercase text-emerald-900">
                  Colaboradores que serão encaminhados agora ({{ prontasEnvioModalLista.length }}):
                </p>
                <ul class="text-xs text-emerald-950 space-y-0.5 max-h-28 overflow-y-auto pl-4 list-disc">
                  <li v-for="p in prontasEnvioModalLista" :key="p.funcionario_id">
                    <b>{{ p.nome }}</b> <span class="text-emerald-800/80">(SIAPE: {{ p.matricula }})</span>
                  </li>
                </ul>
              </div>
            </div>

            <!-- Lote 100% Completo -->
            <div v-if="resumoLoteData.lote_completo" class="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs flex items-center gap-2 font-medium">
              <span class="text-base">✅</span>
              <span>
                <b>Conjunto de escalas completo e conferido!</b> Todos os {{ resumoLoteData.total_colaboradores }} colaboradores da unidade possuem escala válida e sem pendências impeditivas.
              </span>
            </div>

            <!-- Observação / Justificativa do Envio do Lote -->
            <div class="space-y-1.5">
              <label class="block text-xs font-bold uppercase text-paper-sidebar">
                Observação / Justificativa do Envio do Lote
                <span v-if="resumoLoteData.sem_escala.length > 0 && !loteApenasCorretas && !isModoPostoInformativo" class="text-rose-600">* (Obrigatória para lote incompleto)</span>
                <span v-else-if="isModoPostoInformativo" class="text-amber-800 font-normal normal-case">(Opcional — envio do posto para revisão da Chefia da Unidade)</span>
                <span v-else-if="loteApenasCorretas" class="text-emerald-700 font-normal normal-case">(Opcional no envio somente de escalas corretas)</span>
              </label>
              <textarea 
                v-model="loteJustificativa" 
                rows="2"
                :placeholder="loteApenasCorretas ? 'Observação opcional sobre este envio parcial das escalas corretas...' : 'Informe observações sobre o envio deste lote (obrigatório caso existam colaboradores sem escala no lote)...'"
                class="form-control text-xs w-full"
              ></textarea>
            </div>

            <!-- Identificação do Registro de Envio -->
            <div class="p-3 bg-slate-50 rounded-xl border border-slate-200 text-[11px] text-slate-600 flex flex-wrap items-center justify-between gap-2">
              <div>
                <b>Responsável pela conferência/ação:</b> <span class="font-mono text-slate-900 font-bold">{{ authStore.user?.username || 'usuário autenticado' }}</span>
              </div>
              <div>
                <b>Rastreabilidade:</b> Data/hora e histórico de movimentações são registrados automaticamente.
              </div>
            </div>
          </template>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex flex-wrap items-center justify-end gap-3">
          <button 
            type="button" 
            @click="showLoteModal = false" 
            class="px-4 py-2 text-xs font-bold text-gray-700 hover:bg-gray-200 rounded-lg transition-colors cursor-pointer"
          >
            Cancelar
          </button>
          <button 
            type="button" 
            @click="confirmarEnvioLote" 
            :disabled="loteSubmitDisabled"
            class="px-5 py-2 text-white rounded-lg text-xs font-bold transition-colors shadow-sm disabled:opacity-50 flex items-center gap-2 cursor-pointer"
            :class="loteApenasCorretas && (loteModalTipo === 'DIVGP' || loteModalTipo === 'REVISAO') ? 'bg-emerald-600 hover:bg-emerald-500' : 'bg-paper-primary hover:bg-paper-primary-hover'"
          >
            <ArrowUpCircleIcon class="h-4 w-4" />
            <span>
              {{
                enviandoLote
                  ? 'Processando Lote...'
                  : (loteApenasCorretas && (loteModalTipo === 'DIVGP' || loteModalTipo === 'REVISAO')
                      ? `Enviar Somente ${qtdProntasEnvioModal} Escala(s) Correta(s)`
                      : `Confirmar Envio de ${qtdProntasEnvioModal} Escala(s)`)
              }}
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- MODAL 5: DEVOLUÇÃO PARA CORREÇÃO           -->
    <!-- ========================================== -->
    <div 
      v-if="showDevolverModal" 
      class="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4"
      @click.self="showDevolverModal = false"
    >
      <div class="bg-white rounded-2xl shadow-2xl w-full max-w-lg border border-gray-200 overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        <div class="bg-rose-700 text-white px-6 py-4 flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <ArrowUturnLeftIcon class="h-5 w-5 text-rose-200" />
            <div>
              <h3 class="font-bold text-base">
                {{ devolverLoteMode ? 'Devolver Lote para Unidade Revisar' : 'Devolver Escala para Correção' }}
              </h3>
              <p class="text-xs text-rose-100" v-if="devolverLoteMode">
                {{ gradesElegiveisDevolucaoDivgp.length }} escala(s) em avaliação na DIVGP serão devolvidas ao órgão de origem
              </p>
              <p class="text-xs text-rose-100" v-else-if="devolverTargetRow">
                {{ devolverTargetRow.nome }} (SIAPE: {{ devolverTargetRow.matricula }})
              </p>
            </div>
          </div>
          <button @click="showDevolverModal = false" class="text-rose-200 hover:text-white p-1 rounded-lg cursor-pointer">
            <XMarkIcon class="h-5 w-5" />
          </button>
        </div>

        <div class="p-6 space-y-4">
          <div v-if="devolverError" class="p-3 bg-rose-50 border border-rose-300 text-rose-800 rounded-xl text-xs font-semibold">
            ⚠️ {{ devolverError }}
          </div>
          <div class="space-y-1.5">
            <label class="block text-xs font-bold uppercase text-gray-700">
              Justificativa de Devolução <span class="text-rose-600">*</span>
            </label>
            <textarea 
              v-model="devolverMotivoInput" 
              rows="4"
              placeholder="Descreva o motivo da devolução e os ajustes necessários na escala..."
              class="form-control text-xs w-full"
            ></textarea>
            <p class="text-[11px] text-gray-500">
              {{ devolverLoteMode
                ? 'As escalas selecionadas pelos filtros atuais retornarão à unidade de origem com o status '
                : 'A escala mudará para o status '
              }}<b>🟠 Devolvida para correção</b> e a justificativa ficará registrada no histórico de movimentações.
            </p>
          </div>
        </div>

        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex justify-end gap-3">
          <button 
            type="button" 
            @click="showDevolverModal = false" 
            class="px-4 py-2 text-xs font-bold text-gray-700 hover:bg-gray-200 rounded-lg cursor-pointer"
          >
            Cancelar
          </button>
          <button 
            type="button" 
            @click="confirmarDevolucaoGrade" 
            :disabled="devolvendoGrade || devolverMotivoInput.trim().length < 3 || (devolverLoteMode && gradesElegiveisDevolucaoDivgp.length === 0)"
            class="px-5 py-2 bg-rose-600 hover:bg-rose-700 text-white rounded-lg text-xs font-bold transition-colors shadow-sm disabled:opacity-50 cursor-pointer"
          >
            {{ devolvendoGrade
              ? 'Devolvendo...'
              : (devolverLoteMode ? `Devolver ${gradesElegiveisDevolucaoDivgp.length} Escala(s) p/ Unidade` : 'Confirmar Devolução para Correção')
            }}
          </button>
        </div>
      </div>
    </div>

    <!-- ========================================== -->
    <!-- MODAL 6: HISTÓRICO DE MOVIMENTAÇÕES        -->
    <!-- ========================================== -->
    <div 
      v-if="showHistoricoModal" 
      class="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
      @click.self="showHistoricoModal = false"
    >
      <div class="bg-white rounded-2xl shadow-2xl w-full max-w-3xl border border-gray-200 overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
        <!-- Header -->
        <div class="bg-paper-sidebar text-white px-6 py-4 flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <ClockIcon class="h-6 w-6 text-amber-300" />
            <div>
              <h3 class="font-bold text-base">{{ historicoModalTitulo }}</h3>
              <p class="text-xs text-blue-200">{{ historicoModalSubtitulo }}</p>
            </div>
          </div>
          <button @click="showHistoricoModal = false" class="text-gray-300 hover:text-white p-1 rounded-lg cursor-pointer">
            <XMarkIcon class="h-5 w-5" />
          </button>
        </div>

        <!-- Resumo de Rastreabilidade da Escala (quando individual) -->
        <div v-if="historicoTargetRow" class="px-6 py-3 bg-slate-50 border-b border-gray-200 grid grid-cols-1 sm:grid-cols-4 gap-2 text-xs">
          <div class="p-2 bg-white rounded-lg border border-gray-200">
            <span class="text-[10px] font-bold uppercase text-blue-700 block">📤 Enviado por</span>
            <span class="font-bold text-gray-900">{{ historicoTargetRow.enviado_por || '-' }}</span>
            <span v-if="historicoTargetRow.data_envio" class="block text-[10px] text-gray-500">{{ formatDateTimeBR(historicoTargetRow.data_envio) }}</span>
          </div>
          <div class="p-2 bg-white rounded-lg border border-gray-200">
            <span class="text-[10px] font-bold uppercase text-purple-700 block">👁 Revisado por</span>
            <span class="font-bold text-gray-900">{{ historicoTargetRow.revisado_por || '-' }}</span>
            <span v-if="historicoTargetRow.data_revisao" class="block text-[10px] text-gray-500">{{ formatDateTimeBR(historicoTargetRow.data_revisao) }}</span>
          </div>
          <div class="p-2 bg-white rounded-lg border border-gray-200">
            <span class="text-[10px] font-bold uppercase text-emerald-700 block">✅ Aprovado / Publicado</span>
            <span class="font-bold text-gray-900">{{ historicoTargetRow.aprovado_por || historicoTargetRow.publicado_por || '-' }}</span>
            <span v-if="historicoTargetRow.data_aprovacao || historicoTargetRow.data_publicacao" class="block text-[10px] text-gray-500">
              {{ formatDateTimeBR(historicoTargetRow.data_aprovacao || historicoTargetRow.data_publicacao) }}
            </span>
          </div>
          <div class="p-2 bg-white rounded-lg border border-gray-200">
            <span class="text-[10px] font-bold uppercase text-rose-700 block">↩ Última Devolução</span>
            <span class="font-bold text-gray-900">{{ historicoTargetRow.devolvido_por || '-' }}</span>
            <span v-if="historicoTargetRow.data_devolucao" class="block text-[10px] text-gray-500">{{ formatDateTimeBR(historicoTargetRow.data_devolucao) }}</span>
          </div>
        </div>

        <!-- Body -->
        <div class="p-6 max-h-[65vh] overflow-y-auto">
          <div v-if="loadingHistorico" class="py-12 text-center text-gray-500">
            <div class="w-8 h-8 border-4 border-paper-primary border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
            <span>Carregando histórico de movimentações...</span>
          </div>

          <div v-else-if="historicoLista.length === 0" class="py-10 text-center text-gray-500 text-xs">
            Nenhuma movimentação registrada até o momento para esta seleção.
          </div>

          <div v-else class="space-y-3">
            <div 
              v-for="item in historicoLista" 
              :key="item.id"
              class="p-3.5 rounded-xl border border-gray-200 bg-white hover:bg-slate-50/70 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-2"
            >
              <div class="space-y-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-100 text-slate-800 border border-slate-300 font-mono">
                    {{ item.acao }}
                  </span>
                  <span v-if="item.funcionario_nome" class="text-xs font-bold text-paper-sidebar">
                    {{ item.funcionario_nome }} <span class="text-gray-400 font-mono text-[10px]">({{ item.funcionario_matricula }})</span>
                  </span>
                  <span class="text-[11px] text-gray-500">
                    <template v-if="item.status_anterior">
                      {{ getStatusDisplayLabel(item.status_anterior) }} →
                    </template>
                    <b>{{ getStatusDisplayLabel(item.status_novo) }}</b>
                  </span>
                </div>
                <p v-if="item.justificativa" class="text-xs text-gray-700 bg-amber-50/60 border border-amber-200/80 px-2.5 py-1 rounded-lg">
                  💬 {{ item.justificativa }}
                </p>
              </div>
              <div class="text-right shrink-0 text-[11px] text-gray-500">
                <div class="font-bold text-gray-800">👤 {{ item.usuario }}</div>
                <div class="font-mono text-[10px]">{{ formatDateTimeBR(item.data_hora) }}</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex justify-end">
          <button 
            type="button" 
            @click="showHistoricoModal = false" 
            class="px-5 py-2 bg-paper-primary hover:bg-paper-primary-hover text-white rounded-lg text-xs font-bold cursor-pointer"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

    <!-- ========================================================================= -->
    <!-- MODAL 8: CENTRAL DE FÉRIAS (FONTE ÚNICA, IMPORTAÇÃO CONTROLADA E DIVGP)   -->
    <!-- ========================================================================= -->
    <div 
      v-if="showCentralFeriasModal" 
      class="fixed inset-0 z-50 bg-black/50 backdrop-blur-xs flex items-center justify-center p-4 overflow-y-auto"
      @click.self="showCentralFeriasModal = false"
    >
      <div class="bg-white rounded-2xl shadow-2xl w-full max-w-4xl border border-gray-200 overflow-hidden my-8 animate-in fade-in zoom-in-95 duration-150">
        <!-- Header -->
        <div class="bg-paper-sidebar text-white px-6 py-4 flex items-center justify-between">
          <div class="flex items-center gap-3">
            <div class="p-2 bg-amber-400/20 rounded-xl border border-amber-300/30">
              <SunIcon class="h-6 w-6 text-amber-300" />
            </div>
            <div>
              <h3 class="font-bold text-base">
                Integração e Gerenciamento de Férias · Fonte Única Oficial (DIVGP)
              </h3>
              <p class="text-xs text-blue-200">
                Competência: {{ mesesNomes[selectedMes - 1] }} / {{ selectedAno }} · Sincronização automática com a tela de elaboração das escalas
              </p>
            </div>
          </div>
          <!--button @click="showCentralFeriasModal = false" class="text-gray-300 hover:text-white p-1 rounded-lg cursor-pointer">
            <XMarkIcon class="h-5 w-5" />
          </button-->
        </div>

        <!-- Tabs da Central de Férias -->
        <div class="bg-slate-50 border-b border-gray-200 px-6 pt-3 flex items-center justify-between flex-wrap gap-2">
          <div class="flex items-center gap-4">
            <button
              type="button"
              @click="centralFeriasTab = 'fonte_unica'"
              class="pb-2.5 text-xs font-bold border-b-2 transition-colors cursor-pointer"
              :class="centralFeriasTab === 'fonte_unica' ? 'border-paper-primary text-paper-primary' : 'border-transparent text-gray-500 hover:text-gray-800'"
            >
              🏖️ Fonte Única de Férias ({{ feriasConsolidadoLista.length }})
            </button>
            <button
              v-if="authStore.isAdmin"
              type="button"
              @click="centralFeriasTab = 'importacao'"
              class="pb-2.5 text-xs font-bold border-b-2 transition-colors cursor-pointer"
              :class="centralFeriasTab === 'importacao' ? 'border-amber-600 text-amber-700' : 'border-transparent text-gray-500 hover:text-gray-800'"
            >
              📥 Processo Controlado de Importação (CSV / Planilha RH)
            </button>
          </div>

          <button
            v-if="authStore.isAdmin"
            type="button"
            @click="executarRessincronizacaoFeriasEscalas"
            :disabled="sincronizandoFerias"
            class="mb-2 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-colors cursor-pointer disabled:opacity-50"
            title="Refletir e atualizar automaticamente todos os períodos de férias cadastrados nas escalas do mês"
          >
            {{ sincronizandoFerias ? 'Sincronizando...' : '🔄 Sincronizar Férias com Escalas do Mês' }}
          </button>
        </div>

        <!-- Body -->
        <div class="p-6 max-h-[75vh] overflow-y-auto space-y-5">
          <!-- ABA 1: FONTE ÚNICA DE FÉRIAS & CADASTRO DIVGP -->
          <template v-if="centralFeriasTab === 'fonte_unica'">
            <!-- Governança e Responsabilidade Oficial -->
            <div class="p-3.5 rounded-xl bg-blue-50/70 border border-blue-200 text-xs text-blue-950 flex flex-wrap items-center justify-between gap-2">
              <div>
                <b>📌 Fonte Única e Origem Oficial dos Dados:</b> Os períodos de férias são gerenciados exclusivamente pela <b>DIVGP</b> (via cadastro direto ou importação controlada de planilha do RH/SIGEPE) e refletem automaticamente a sigla <b>FE</b> bloqueada na elaboração da escala.
              </div>
              <span v-if="!authStore.isAdmin" class="px-2 py-0.5 rounded bg-amber-100 text-amber-900 font-bold border border-amber-300">
                Modo Visualização (Edição restrita à DIVGP)
              </span>
            </div>

            <!-- Formulário de Cadastro / Alteração de Férias (Exclusivo DIVGP) -->
            <div v-if="authStore.isAdmin" class="p-4 rounded-xl bg-gray-50 border border-gray-200 space-y-3">
              <div class="flex items-center justify-between">
                <h4 class="text-xs font-bold uppercase text-paper-sidebar">
                  {{ centralFeriasEditId ? '✏️ Alterar / Corrigir Período de Férias (Atualiza a Escala Automaticamente)' : '➕ Cadastrar Novo Período de Férias na Fonte Única (DIVGP)' }}
                </h4>
                <button
                  v-if="centralFeriasEditId"
                  type="button"
                  @click="cancelarEdicaoCentralFerias"
                  class="text-xs text-gray-500 hover:text-gray-800 underline cursor-pointer"
                >
                  Cancelar edição
                </button>
              </div>

              <div v-if="centralFeriasError" class="p-2.5 bg-rose-50 border border-rose-300 text-rose-800 rounded-lg text-xs font-semibold">
                ⚠️ {{ centralFeriasError }}
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-5 gap-3 items-end">
                <div class="sm:col-span-2">
                  <label class="block text-[11px] font-bold uppercase text-gray-600 mb-1">Colaborador *</label>
                  <select
                    v-model="centralFeriasForm.funcionario_id"
                    :disabled="!!centralFeriasEditId"
                    class="form-control text-xs w-full"
                  >
                    <option :value="0">Selecione o colaborador...</option>
                    <option v-for="f in funcionariosOrdenadosCentralFerias" :key="f.id" :value="f.id">
                      {{ f.matricula }} - {{ f.nome }}
                    </option>
                  </select>
                </div>
                <div>
                  <label class="block text-[11px] font-bold uppercase text-gray-600 mb-1">Data Inicial *</label>
                  <input v-model="centralFeriasForm.data_inicio" type="date" class="form-control text-xs w-full" />
                </div>
                <div>
                  <label class="block text-[11px] font-bold uppercase text-gray-600 mb-1">Data Final *</label>
                  <input v-model="centralFeriasForm.data_fim" type="date" class="form-control text-xs w-full" />
                </div>
                <div>
                  <label class="block text-[11px] font-bold uppercase text-gray-600 mb-1">Origem Oficial</label>
                  <select v-model="centralFeriasForm.origem_dados" class="form-control text-xs w-full">
                    <option value="CADASTRO_DIVGP">Cadastro DIVGP</option>
                    <option value="IMPORTACAO_PLANILHA">Importação Planilha RH</option>
                    <option value="INTEGRACAO_RH">Sistema de Origem (SIGEPE/RH)</option>
                  </select>
                </div>
              </div>

              <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
                <input
                  v-model="centralFeriasForm.observacao"
                  type="text"
                  placeholder="Observação / Motivo da inclusão ou alteração de datas (opcional)..."
                  class="form-control text-xs flex-1"
                />
                <button
                  type="button"
                  @click="salvarFeriasCentral"
                  :disabled="salvandoCentralFerias"
                  class="px-4 py-2 bg-paper-primary hover:bg-paper-primary-hover text-white rounded-lg text-xs font-bold transition-colors cursor-pointer shrink-0"
                >
                  {{ salvandoCentralFerias ? 'Salvando e Sincronizando Escala...' : (centralFeriasEditId ? 'Salvar Correção & Atualizar Escala' : 'Registrar Férias & Atualizar Escala') }}
                </button>
              </div>
            </div>

            <!-- Filtros da Lista Consolidada -->
            <div class="flex flex-wrap items-center justify-between gap-3">
              <div class="flex items-center gap-2 flex-1 min-w-[220px]">
                <input
                  v-model="centralFeriasSearch"
                  @input="carregarFeriasConsolidado"
                  type="text"
                  placeholder="Filtrar férias por nome ou SIAPE..."
                  class="form-control text-xs w-full max-w-xs"
                />
                <label class="inline-flex items-center gap-1.5 text-xs text-gray-700 cursor-pointer select-none">
                  <input type="checkbox" v-model="centralFeriasApenasMesAtual" @change="carregarFeriasConsolidado" class="rounded text-paper-primary" />
                  <span>Apenas {{ mesesNomes[selectedMes - 1] }}/{{ selectedAno }}</span>
                </label>
              </div>
              <span class="text-xs text-gray-500 font-semibold">
                Total listado: <b>{{ feriasConsolidadoLista.length }}</b> registro(s)
              </span>
            </div>

            <!-- Tabela Consolidada da Fonte Única de Férias -->
            <div class="border border-gray-200 rounded-xl overflow-hidden">
              <table class="w-full text-xs text-left">
                <thead class="bg-gray-50 text-gray-700 uppercase font-bold text-[10.5px] border-b border-gray-200">
                  <tr>
                    <th class="px-3 py-2.5">Colaborador (SIAPE)</th>
                    <th class="px-3 py-2.5">Unidade / Posto</th>
                    <th class="px-3 py-2.5">Período de Férias</th>
                    <th class="px-3 py-2.5 text-center">Origem Oficial & Responsável</th>
                    <th class="px-3 py-2.5 text-center">Reflexo na Escala</th>
                    <th v-if="authStore.isAdmin" class="px-3 py-2.5 text-center">Ações DIVGP</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-gray-100">
                  <tr v-if="loadingCentralFerias">
                    <td :colspan="authStore.isAdmin ? 6 : 5" class="py-10 text-center text-gray-500">
                      Carregando Fonte Única de Férias...
                    </td>
                  </tr>
                  <tr v-else-if="feriasConsolidadoLista.length === 0">
                    <td :colspan="authStore.isAdmin ? 6 : 5" class="py-10 text-center text-gray-500">
                      Nenhum período de férias encontrado para os filtros selecionados.
                    </td>
                  </tr>
                  <tr v-else v-for="fer in feriasConsolidadoLista" :key="fer.id" class="hover:bg-slate-50">
                    <td class="px-3 py-2.5">
                      <div class="font-bold text-gray-900">{{ fer.nome }}</div>
                      <div class="text-[10px] text-gray-500 font-mono">SIAPE: {{ fer.matricula }} · {{ fer.cargo }}</div>
                    </td>
                    <td class="px-3 py-2.5 text-[11px] text-gray-700">
                      <div class="font-semibold">{{ fer.uorg_nome }}</div>
                      <div class="text-[10px] text-gray-500">Posto: {{ fer.posto_nome }}</div>
                    </td>
                    <td class="px-3 py-2.5 font-mono text-xs font-bold text-rose-800">
                      {{ formatDateBR(fer.data_inicio) }} a {{ formatDateBR(fer.data_fim) }}
                      <span class="block text-[10px] font-sans font-normal text-gray-500">({{ fer.dias_total }} dias)</span>
                    </td>
                    <td class="px-3 py-2.5 text-center">
                      <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-50 text-blue-800 border border-blue-200">
                        {{ fer.origem_dados }}
                      </span>
                      <div class="text-[10px] text-gray-500 mt-0.5">
                        Atu: <b>{{ fer.login || 'DIVGP' }}</b>
                      </div>
                    </td>
                    <td class="px-3 py-2.5 text-center">
                      <span
                        class="px-2 py-0.5 rounded-full text-[10px] font-bold"
                        :class="fer.grade_sincronizada ? 'bg-emerald-100 text-emerald-900 border border-emerald-300' : 'bg-amber-100 text-amber-900 border border-amber-300'"
                      >
                        {{ fer.grade_sincronizada ? '✓ Refletida na Escala (FE)' : '⚡ Sincronizável' }}
                      </span>
                    </td>
                    <td v-if="authStore.isAdmin" class="px-3 py-2.5 text-center space-x-1 whitespace-nowrap">
                      <button
                        type="button"
                        @click="iniciarEdicaoCentralFerias(fer)"
                        class="p-1 text-paper-primary hover:bg-blue-50 rounded cursor-pointer"
                        title="Alterar / Corrigir Datas das Férias"
                      >
                        <PencilSquareIcon class="h-4 w-4 inline" />
                      </button>
                      <button
                        type="button"
                        @click="excluirFeriasCentral(fer)"
                        class="p-1 text-rose-600 hover:bg-rose-50 rounded cursor-pointer"
                        title="Excluir Período de Férias"
                      >
                        <TrashIcon class="h-4 w-4 inline" />
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </template>

          <!-- ABA 2: PROCESSO CONTROLADO DE IMPORTAÇÃO DE FÉRIAS (DIVGP) -->
          <template v-else>
            <div class="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 space-y-1.5">
              <p class="font-bold">📥 Processo Controlado de Importação de Férias (Sistema de Origem / Planilha RH)</p>
              <p>
                Informe ou cole abaixo os registros exportados do sistema oficial de RH/SIGEPE (ou selecione um arquivo <code>.csv</code> / <code>.txt</code>) no formato:
                <code class="bg-white px-1.5 py-0.5 rounded border border-amber-300 font-mono">MATRICULA;DATA_INICIO;DATA_FIM;OBSERVACAO</code>
                (aceita separador <code>;</code>, <code>,</code> ou tabulação e datas em <code>DD/MM/AAAA</code> ou <code>AAAA-MM-DD</code>).
              </p>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-bold uppercase text-gray-600 mb-1">Carregar Arquivo CSV / TSV (Opcional)</label>
                <input
                  type="file"
                  accept=".csv,.tsv,.txt"
                  @change="onArquivoImportacaoFeriasChange"
                  class="form-control text-xs w-full"
                />
              </div>
              <div>
                <label class="block text-xs font-bold uppercase text-gray-600 mb-1">Identificação do Lote / Origem</label>
                <input
                  v-model="importacaoFeriasLoteNome"
                  type="text"
                  placeholder="Ex: SIGEPE-FERIAS-2026-11"
                  class="form-control text-xs w-full"
                />
              </div>
            </div>

            <div>
              <label class="block text-xs font-bold uppercase text-gray-600 mb-1">
                Linhas para Importação (Matrícula;Data_Início;Data_Fim;Observação)
              </label>
              <textarea
                v-model="importacaoFeriasTexto"
                rows="5"
                placeholder="Exemplo:&#10;1234567;01/12/2026;15/12/2026;1ª Parcela Férias SIGEPE&#10;2345678;10/12/2026;24/12/2026;Férias Regulamentares"
                class="form-control text-xs font-mono w-full"
              ></textarea>
            </div>

            <div class="flex items-center justify-end gap-3">
              <button
                type="button"
                @click="executarImportacaoFerias(true)"
                :disabled="processandoImportacaoFerias || !importacaoFeriasTexto.trim()"
                class="px-4 py-2 bg-slate-700 hover:bg-slate-800 text-white rounded-lg text-xs font-bold cursor-pointer disabled:opacity-50"
              >
                1. Pré-Validar Lote
              </button>
              <button
                type="button"
                @click="executarImportacaoFerias(false)"
                :disabled="processandoImportacaoFerias || !importacaoFeriasTexto.trim()"
                class="px-5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-lg text-xs font-bold cursor-pointer disabled:opacity-50"
              >
                2. Confirmar Importação & Atualizar Escalas
              </button>
            </div>

            <!-- Resultado da Pré-Validação ou Importação -->
            <div v-if="resultadoImportacaoFerias" class="p-4 rounded-xl border border-gray-200 bg-gray-50 space-y-3 text-xs">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="font-bold text-gray-900">
                  {{ resultadoImportacaoFerias.apenas_validar ? '🔎 Resultado da Pré-Validação do Lote' : '✅ Importação Controlada Concluída' }}
                  ({{ resultadoImportacaoFerias.lote_importacao }})
                </span>
                <div class="flex items-center gap-2">
                  <span class="px-2 py-0.5 rounded bg-emerald-100 text-emerald-900 font-bold">
                    Válidos: {{ resultadoImportacaoFerias.total_validos }}
                  </span>
                  <span v-if="!resultadoImportacaoFerias.apenas_validar" class="px-2 py-0.5 rounded bg-blue-100 text-blue-900 font-bold">
                    Inseridos: {{ resultadoImportacaoFerias.inseridos }} · Atualizados: {{ resultadoImportacaoFerias.atualizados }}
                  </span>
                  <span v-if="resultadoImportacaoFerias.total_erros > 0" class="px-2 py-0.5 rounded bg-rose-100 text-rose-900 font-bold">
                    Inconsistências: {{ resultadoImportacaoFerias.total_erros }}
                  </span>
                </div>
              </div>

              <div v-if="resultadoImportacaoFerias.erros?.length > 0" class="p-3 bg-rose-50 border border-rose-200 rounded-lg text-rose-900 space-y-1">
                <p class="font-bold">Erros encontrados na validação:</p>
                <ul class="list-disc pl-4 space-y-0.5">
                  <li v-for="e in resultadoImportacaoFerias.erros" :key="e.linha">
                    Linha {{ e.linha }} (Matrícula: {{ e.matricula }}): {{ e.erro }}
                  </li>
                </ul>
              </div>
            </div>
          </template>
        </div>

        <!-- Footer -->
        <div class="px-6 py-4 border-t border-gray-200 bg-gray-50 flex justify-end">
          <button 
            type="button" 
            @click="showCentralFeriasModal = false" 
            class="px-5 py-2 bg-paper-primary hover:bg-paper-primary-hover text-white rounded-lg text-xs font-bold cursor-pointer"
          >
            Fechar
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue';
import { 
  CalendarDaysIcon, 
  DocumentDuplicateIcon, 
  PlusIcon, 
  UserGroupIcon, 
  SunIcon, 
  ArrowsRightLeftIcon, 
  PencilSquareIcon, 
  TrashIcon,
  CheckCircleIcon,
  MegaphoneIcon,
  LockClosedIcon,
  EyeIcon,
  MagnifyingGlassIcon,
  XMarkIcon,
  ArrowUpCircleIcon,
  ArrowUturnLeftIcon,
  CalendarIcon,
  TableCellsIcon,
  ClockIcon,
  PrinterIcon
} from '@heroicons/vue/24/outline';

import api from '../services/api';
import gradeService, { ColaboradorGradeRow, GradeIndicators, ResumoLoteUnidade, GradeMovimentacaoItem, FeriasConsolidadoItem } from '../services/gradeService';
import divgpService from '../services/divgpService';
import gerenciaService, { UserScopeResponse } from '../services/gerenciaService';
import { useAuthStore } from '../stores/auth';
import { useSearchFilterState } from '../composables/useSearchFilterState';

const authStore = useAuthStore();
const userScope = ref<UserScopeResponse | null>(null);

// ==========================================
// Constantes & Nomes dos Meses
// ==========================================
const mesesNomes = [
  'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
  'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'
];
const diasSemanaNomes = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];
const anosDisponiveis = [2024, 2025, 2026, 2027, 2028];

// ==========================================
// Estado Principal de Filtros & Visualização
// ==========================================
const currentDate = new Date();
const selectedMes = ref<number>(currentDate.getMonth() + 1); // 1-12
const selectedAno = ref<number>(currentDate.getFullYear());
const selectedUnidadeId = ref<number | undefined>(undefined);
const incluirSubordinadas = ref<boolean>(true);
const selectedCargoId = ref<number | undefined>(undefined);
const selectedPostoId = ref<number | undefined>(undefined);
const selectedStatus = ref<string>('Todos');
const searchTerm = ref<string>('');

// Modo de visualização: 'tabela' (grade matricial mensal) ou 'calendario' (calendário mensal por dia)
const viewMode = ref<'tabela' | 'calendario'>('tabela');

// Persistência automática do status da última pesquisa/filtro
const { clearSavedState: clearSavedGradeFilters } = useSearchFilterState('grade', {
  selectedMes,
  selectedAno,
  selectedUnidadeId,
  incluirSubordinadas,
  selectedCargoId,
  selectedPostoId,
  selectedStatus,
  searchTerm
});

const loading = ref<boolean>(false);
const matrixData = ref<ColaboradorGradeRow[]>([]);
const indicators = reactive<GradeIndicators>({
  total_colaboradores: 0,
  total_ferias: 0,
  total_multiplas_lotacoes: 0,
  total_inconsistencias: 0
});

// Ordenação da grade: 'cargo_escala' (Cargo -> Cód. Escala -> Turnos dos dias -> Nome), 'cargo', 'escala', 'dias_alocados', 'nome', 'horas' ou dia específico (ex: 'dia_10')
const sortColumn = ref<string>('cargo_escala');
const sortDirection = ref<'asc' | 'desc'>('asc');

// Dia selecionado para destacar os colaboradores em escala
const selectedDiaHighlight = ref<number | null>(null);

// Helpers para verificar e quantificar dados de escala do colaborador no mês
const hasDadosEscala = (row: ColaboradorGradeRow): boolean => {
  if (row.grade_id && row.total_horas_escaladas !== undefined && row.total_horas_escaladas > 0) return true;
  if (!row.dias || !Array.isArray(row.dias)) return false;
  return row.dias.some(d => !!d.sigla || d.is_ferias || d.is_outra_unidade);
};

const countDiasAlocados = (row: ColaboradorGradeRow): number => {
  if (!row.dias || !Array.isArray(row.dias)) return 0;
  return row.dias.filter(d => !!d.sigla || d.is_ferias || d.is_outra_unidade).length;
};

// Formata matrícula - nome - cargo limitado a 70 caracteres (com reticências quando exceder)
const formatProfissional70 = (row: ColaboradorGradeRow): string => {
  const matriculaPart = row.matricula ? `${row.matricula} - ` : '';
  const cargoPart = (row.cargo && row.cargo !== '-') ? ` (${row.cargo})` : '';
  const fullText = `${matriculaPart}${row.nome || ''}${cargoPart}`;
  if (fullText.length <= 70) return fullText;
  return fullText.slice(0, 67) + '...';
};

const hasPlantaoNoDia = (row: ColaboradorGradeRow, dia: number): boolean => {
  if (!row.dias || !Array.isArray(row.dias)) return false;
  const d = row.dias.find(item => item.dia === dia);
  if (!d) return false;
  // Considera em escala quem tem sigla de plantão ou plantão em outra unidade
  return !!d.sigla || !!d.is_outra_unidade;
};

const toggleDiaHighlight = (dia: number) => {
  if (selectedDiaHighlight.value === dia) {
    selectedDiaHighlight.value = null;
    sortColumn.value = 'cargo_escala';
    sortDirection.value = 'asc';
  } else {
    selectedDiaHighlight.value = dia;
    sortColumn.value = 'dia_' + dia;
    sortDirection.value = 'asc';
  }
};

// ==========================================
// Barra de Rolagem Horizontal Superior Sincronizada
// ==========================================
const topScrollContainer = ref<HTMLDivElement | null>(null);
const bottomScrollContainer = ref<HTMLDivElement | null>(null);
const matrixTableRef = ref<HTMLTableElement | null>(null);
const tableScrollWidth = ref<number>(0);
let isSyncingScroll = false;

const handleTopScroll = () => {
  if (isSyncingScroll) return;
  isSyncingScroll = true;
  if (bottomScrollContainer.value && topScrollContainer.value) {
    bottomScrollContainer.value.scrollLeft = topScrollContainer.value.scrollLeft;
  }
  requestAnimationFrame(() => {
    isSyncingScroll = false;
  });
};

const handleBottomScroll = () => {
  if (isSyncingScroll) return;
  isSyncingScroll = true;
  if (topScrollContainer.value && bottomScrollContainer.value) {
    topScrollContainer.value.scrollLeft = bottomScrollContainer.value.scrollLeft;
  }
  requestAnimationFrame(() => {
    isSyncingScroll = false;
  });
};

const syncScrollWidth = () => {
  nextTick(() => {
    if (matrixTableRef.value) {
      tableScrollWidth.value = matrixTableRef.value.scrollWidth || 0;
    }
  });
};

const toggleSort = (col: string) => {
  if (sortColumn.value === col) {
    sortDirection.value = sortDirection.value === 'asc' ? 'desc' : 'asc';
  } else {
    sortColumn.value = col;
    // Para dias_alocados, horas e ch_informada o padrão útil é decrescente; para dia específico (dia_) a ordenação solicitada é ascendente por código/cargo/nome
    sortDirection.value = (col === 'dias_alocados' || col === 'horas' || col === 'ch_informada') ? 'desc' : 'asc';
  }
};

const sortedMatrixData = computed(() => {
  let list = [...matrixData.value];

  // Filtra imediatamente a grade por Categoria / Cargo se selecionada
  if (selectedCargoId.value) {
    const targetCid = Number(selectedCargoId.value);
    list = list.filter(row => Number(row.cargo_id) === targetCid);
  }

  // Filtra imediatamente a grade por Posto de Serviço se selecionado
  if (selectedPostoId.value) {
    const targetPid = Number(selectedPostoId.value);
    list = list.filter(row => {
      if (row.posto_id && Number(row.posto_id) === targetPid) return true;
      if (row.lotacoes_info && row.lotacoes_info.some((l: any) => l.posto_id === targetPid)) return true;
      const matchingPosto = todosPostos.value.find(p => p.id === targetPid);
      if (matchingPosto && row.posto_nome && row.posto_nome.trim().toLowerCase() === matchingPosto.nome.trim().toLowerCase()) return true;
      return false;
    });
  }

  const dir = sortDirection.value === 'asc' ? 1 : -1;
  const col = sortColumn.value;

  // Helper para comparar Cargo (A-Z) e depois Nome (A-Z)
  const compareByCargoAndNome = (a: ColaboradorGradeRow, b: ColaboradorGradeRow, direction: number = 1): number => {
    const cargoA = (a.cargo && a.cargo !== '-' ? a.cargo : 'Sem Cargo').trim();
    const cargoB = (b.cargo && b.cargo !== '-' ? b.cargo : 'Sem Cargo').trim();
    const cmpCargo = cargoA.localeCompare(cargoB, 'pt-BR', { sensitivity: 'base' });
    if (cmpCargo !== 0) return cmpCargo * direction;
    return (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }) * direction;
  };

  return list.sort((a, b) => {
    // 1. Se um dia específico estiver selecionado/destacado (ou ordenação dia_X):
    // Prioridade máxima:
    // 1º: Quem tem alocação/escala no dia (1 antes de 0)
    // 2º: Cargo (A-Z)
    // 3º: Nome do profissional (A-Z)
    if (selectedDiaHighlight.value !== null || col.startsWith('dia_')) {
      const diaNum = selectedDiaHighlight.value !== null 
        ? selectedDiaHighlight.value 
        : parseInt(col.replace('dia_', ''), 10);
      
      const hasPlantaoA = hasPlantaoNoDia(a, diaNum) ? 1 : 0;
      const hasPlantaoB = hasPlantaoNoDia(b, diaNum) ? 1 : 0;

      if (hasPlantaoA !== hasPlantaoB) {
        return hasPlantaoB - hasPlantaoA; // Quem tem alocação no dia vem sempre primeiro
      }

      // Entre quem tem alocação no dia (ou ambos sem alocação no dia):
      // Ordena por Cargo e depois por Nome
      return compareByCargoAndNome(a, b, dir);
    }

    // 2. ORDENAÇÃO GERAL / PADRÃO:
    // Prioridade 1: Quem tem alocação no mês vem antes de quem não tem
    const temAlocacaoA = hasDadosEscala(a) ? 1 : 0;
    const temAlocacaoB = hasDadosEscala(b) ? 1 : 0;
    if (temAlocacaoA !== temAlocacaoB) {
      return temAlocacaoB - temAlocacaoA; // Alocados primeiro (1 antes de 0)
    }

    // Se o usuário clicou especificamente em 'ch_informada', 'horas' ou 'dias_alocados':
    if (col === 'ch_informada') {
      const chA = a.carga_horaria_informada !== null && a.carga_horaria_informada !== undefined ? Number(a.carga_horaria_informada) : -1;
      const chB = b.carga_horaria_informada !== null && b.carga_horaria_informada !== undefined ? Number(b.carga_horaria_informada) : -1;
      if (chA !== chB) {
        return (chA - chB) * dir;
      }
      return compareByCargoAndNome(a, b);
    }

    if (col === 'horas') {
      const hA = a.total_horas_escaladas || 0;
      const hB = b.total_horas_escaladas || 0;
      if (hA !== hB) {
        return (hA - hB) * dir;
      }
      return compareByCargoAndNome(a, b);
    }

    if (col === 'dias_alocados') {
      const countA = countDiasAlocados(a);
      const countB = countDiasAlocados(b);
      if (countA !== countB) {
        return (countA - countB) * dir;
      }
      return compareByCargoAndNome(a, b);
    }

    if (col === 'cargo') {
      const cargoA = (a.cargo && a.cargo !== '-' ? a.cargo : 'Sem Cargo').trim();
      const cargoB = (b.cargo && b.cargo !== '-' ? b.cargo : 'Sem Cargo').trim();
      const cmpCargo = cargoA.localeCompare(cargoB, 'pt-BR', { sensitivity: 'base' });
      if (cmpCargo !== 0) return cmpCargo * dir;
      return (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' });
    }

    if (col === 'escala') {
      const escA = (a.escala_codigo || a.escala_padrao || '').trim();
      const escB = (b.escala_codigo || b.escala_padrao || '').trim();
      const cmpEsc = escA.localeCompare(escB, 'pt-BR', { sensitivity: 'base' });
      if (cmpEsc !== 0) return cmpEsc * dir;
      return compareByCargoAndNome(a, b);
    }

    // Se o usuário clicou na coluna Nome/Profissional:
    if (col === 'nome') {
      // Quando ordenando especificamente pela coluna Nome, mantendo alocados no topo:
      // se a direção for asc/desc, ordena Cargo e Nome
      return compareByCargoAndNome(a, b, dir);
    }

    // Regra padrão solicitada:
    // Primeiro os que têm as alocações, depois por cargo e ordem alfabética dentro desses alocados
    return compareByCargoAndNome(a, b, dir);
  });
});

// Listas de apoio para os filtros e selects
const unidades = ref<any[]>([]);
const cargos = ref<any[]>([]);
const legendas = ref<any[]>([]);
const escalas = ref<any[]>([]);
const todosFuncionarios = ref<any[]>([]);
const todosPostos = ref<any[]>([]);

// Conjunto de IDs de Unidades subordinadas à unidade selecionada (protegido contra ciclos)
const getDescendantUorgIds = (parentId: number): Set<number> => {
  const result = new Set<number>([parentId]);
  const queue = [parentId];
  let iterations = 0;
  while (queue.length > 0 && iterations < 1000) {
    iterations++;
    const curr = queue.shift()!;
    for (const u of unidades.value) {
      if (u.uorg_pai_id === curr && !result.has(u.id)) {
        result.add(u.id);
        queue.push(u.id);
      }
    }
  }
  return result;
};

// Cargos filtrados de acordo com os filtros ativos (Unidade, Subordinadas, Posto)
const sortedCargos = computed(() => {
  // Se não houver funcionários carregados, exibe a lista geral ordenada
  if (!todosFuncionarios.value || todosFuncionarios.value.length === 0) {
    return [...cargos.value].sort((a, b) => {
      return (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' });
    });
  }

  let targetUorgIds: Set<number> | null = null;
  if (selectedUnidadeId.value) {
    if (incluirSubordinadas.value) {
      targetUorgIds = getDescendantUorgIds(selectedUnidadeId.value);
    } else {
      targetUorgIds = new Set<number>([selectedUnidadeId.value]);
    }
  }

  const cargoIdsPresentes = new Set<number>();

  for (const f of todosFuncionarios.value) {
    const cid = Number(f.cargo_id || f.cargo?.id);
    if (!cid) continue;

    if (targetUorgIds || selectedPostoId.value) {
      const lotacoes = f.lotacoes;
      if (Array.isArray(lotacoes)) {
        for (const l of lotacoes) {
          const uId = l.uorg_id || l.unidade_id;
          if (targetUorgIds && (!uId || !targetUorgIds.has(Number(uId)))) {
            continue;
          }
          if (selectedPostoId.value && Number(l.posto_id) !== Number(selectedPostoId.value)) {
            continue;
          }
          cargoIdsPresentes.add(cid);
          break;
        }
      }
    } else {
      cargoIdsPresentes.add(cid);
    }
  }

  const list = cargos.value.filter(c => cargoIdsPresentes.has(c.id));
  return [...list].sort((a, b) => {
    return (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' });
  });
});

const sortedEscalas = computed(() => {
  const seenAbono = new Set<string>();
  const filtered = escalas.value.filter(e => {
    const s = (e.sigla || e.codigo || '').trim().toUpperCase();
    if (s.startsWith('AB')) {
      if (s !== 'ABONO') return false;
      if (seenAbono.has('ABONO')) return false;
      seenAbono.add('ABONO');
    }
    return true;
  });
  return filtered.sort((a, b) => (a.sigla || a.codigo || '').localeCompare(b.sigla || b.codigo || '', 'pt-BR', { sensitivity: 'base' }));
});

const sortedLegendas = computed(() => {
  const escalasSiglas = new Set(sortedEscalas.value.map(e => (e.sigla || '').trim().toUpperCase()));
  const filtered = legendas.value.filter(l => {
    const s = (l.sigla || '').trim().toUpperCase();
    if (s.startsWith('AB') && s !== 'ABONO') return false;
    if (s === 'ABONO' && escalasSiglas.has('ABONO')) return false;
    return true;
  });
  return filtered.sort((a, b) => (a.sigla || '').localeCompare(b.sigla || '', 'pt-BR', { sensitivity: 'base' }));
});

const FOLGAS_AFASTAMENTOS_FIXAS = new Set(['ABONO', 'A', 'F', 'FE', 'FJ', 'FR', 'LM', 'LP']);

const sortedLegendasModalDiaria = computed(() => {
  const escalasSiglas = new Set(sortedEscalas.value.map(e => (e.sigla || '').trim().toUpperCase()));
  return sortedLegendas.value.filter(l => {
    const s = (l.sigla || '').trim().toUpperCase();
    return Boolean(s) && !escalasSiglas.has(s) && !FOLGAS_AFASTAMENTOS_FIXAS.has(s);
  });
});

const allModalSiglasDiariaMap = computed(() => {
  const map = new Map<string, string>();
  for (const e of sortedEscalas.value) {
    if (e.sigla) map.set(e.sigla.trim().toUpperCase(), e.sigla);
  }
  for (const l of sortedLegendasModalDiaria.value) {
    if (l.sigla) {
      const up = l.sigla.trim().toUpperCase();
      if (!map.has(up)) map.set(up, l.sigla);
    }
  }
  for (const f of FOLGAS_AFASTAMENTOS_FIXAS) {
    if (!map.has(f)) map.set(f, f);
  }
  return map;
});

const normalizarSiglaParaSelectModal = (sigla?: string | null): string => {
  if (!sigla) return '';
  const trimmed = sigla.trim();
  if (!trimmed) return '';
  const up = trimmed.toUpperCase();
  if (up === 'AB' || up.startsWith('AB')) return allModalSiglasDiariaMap.value.get('ABONO') || 'ABONO';
  return allModalSiglasDiariaMap.value.get(up) || trimmed;
};

// Conjuntos de IDs de Unidades e Postos que possuem funcionários efetivamente lotados
const uorgIdsComFuncionarios = computed(() => {
  const set = new Set<number>();
  todosFuncionarios.value.forEach(f => {
    if (f.lotacoes && Array.isArray(f.lotacoes)) {
      f.lotacoes.forEach((l: any) => {
        const uId = l.uorg_id || l.unidade_id;
        if (uId) set.add(Number(uId));
      });
    }
  });
  return set;
});

const postoIdsComFuncionarios = computed(() => {
  const set = new Set<number>();
  todosFuncionarios.value.forEach(f => {
    if (f.lotacoes && Array.isArray(f.lotacoes)) {
      f.lotacoes.forEach((l: any) => {
        if (l.posto_id) set.add(Number(l.posto_id));
      });
    }
  });
  return set;
});

// Indica se o usuário logado é Supervisor de Posto(s) de Serviço (1 ou mais postos vinculados)
const isPostoScopedManager = computed(() => {
  if (authStore.isAdmin) return false;
  if (!userScope.value || userScope.value.is_admin || userScope.value.nivel !== 'POSTO') return false;
  return Array.isArray(userScope.value.posto_ids) && userScope.value.posto_ids.length > 0;
});

const isSinglePostoScopedManager = computed(() => {
  return isPostoScopedManager.value && (userScope.value?.posto_ids?.length || 0) <= 1;
});

// Postos filtrados pela UORG selecionada (ordenados alfabeticamente e sem nomes duplicados).
// Quando o usuário é Supervisor de Posto, restringe estritamente aos seus postos autorizados.
const postosFiltrados = computed(() => {
  let list = [...todosPostos.value];
  if (isPostoScopedManager.value) {
    const allowedPostos = new Set<number>(userScope.value?.posto_ids || []);
    list = list.filter(p => allowedPostos.has(Number(p.id)));
  } else if (selectedUnidadeId.value) {
    let targetUorgIds: Set<number>;
    if (incluirSubordinadas.value) {
      targetUorgIds = getDescendantUorgIds(selectedUnidadeId.value);
    } else {
      targetUorgIds = new Set<number>([selectedUnidadeId.value]);
    }
    list = list.filter(p => {
      const uId = p.uorg_id || p.unidade_id;
      // Aceita se o posto pertence à UORG/subordinadas, ou se há funcionário com lotação nessa UORG alocado a este posto
      if (uId && targetUorgIds.has(Number(uId))) return true;
      return false;
    });
  } else {
    // Quando nenhuma unidade está selecionada ("Todas as Unidades"), mostra os postos que possuem funcionários lotados
    // ou todos os postos se não houver funcionários carregados
    if (postoIdsComFuncionarios.value.size > 0) {
      list = list.filter(p => postoIdsComFuncionarios.value.has(p.id));
    }
  }
  
  // Deduplicação por nome no combo para não listar o mesmo posto repetido
  const uniqueMap = new Map<string, any>();
  for (const p of list) {
    const nomeNorm = (p.nome || '').trim().toUpperCase();
    if (!uniqueMap.has(nomeNorm)) {
      uniqueMap.set(nomeNorm, p);
    }
  }
  const uniqueList = Array.from(uniqueMap.values());
  return uniqueList.sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }));
});

// ==========================================
// Permissões de Unidade por Escopo Hierárquico
// Filtra apenas as unidades que possuem funcionários lotados (ou que estejam no escopo do gestor)
// ==========================================
const unidadesDisponiveis = computed(() => {
  const allowedArr = userScope.value?.uorg_ids || userScope.value?.unidade_ids || [];
  const allowedSet = new Set<number>(allowedArr);
  const isRestricted = Boolean(userScope.value && !userScope.value.is_admin && userScope.value.unidade_ids !== null);

  let list = unidades.value.filter(u =>
    uorgIdsComFuncionarios.value.has(u.id) || (isRestricted && allowedSet.has(u.id))
  );

  if (isRestricted) {
    list = list.filter(u => allowedSet.has(u.id));
  }
  return [...list].sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }));
});

// Indica se o usuário logado é gestor restrito a uma única unidade (ex: Chefe de Unidade)
const isSingleUnitScopedManager = computed(() => {
  if (authStore.isAdmin) return false;
  if (!userScope.value || userScope.value.is_admin || userScope.value.nivel === 'DIVGP_ADMIN') return false;
  return unidadesDisponiveis.value.length <= 1;
});

// Formatação hierárquica em árvore das unidades disponíveis (protegido contra recursão infinita)
const unidadesFormatadasHierarquia = computed(() => {
  const list = unidadesDisponiveis.value;
  if (!list || list.length === 0) return [];

  const map = new Map<number, any>();
  const childrenMap = new Map<number | null, any[]>();

  list.forEach(u => {
    map.set(u.id, u);
  });

  list.forEach(u => {
    const pId = u.uorg_pai_id && map.has(u.uorg_pai_id) ? u.uorg_pai_id : null;
    if (!childrenMap.has(pId)) childrenMap.set(pId, []);
    childrenMap.get(pId)!.push(u);
  });

  childrenMap.forEach(arr => {
    arr.sort((a, b) => a.nome.localeCompare(b.nome, 'pt-BR'));
  });

  const result: any[] = [];
  const visited = new Set<number>();

  const traverse = (parentId: number | null, depth: number) => {
    if (depth > 20) return; // Evita estouro de pilha
    const children = childrenMap.get(parentId) || [];
    for (const item of children) {
      if (visited.has(item.id)) continue;
      visited.add(item.id);

      let prefix = '';
      if (depth === 1) prefix = '  ↳ ';
      else if (depth === 2) prefix = '    ↳ ';
      else if (depth >= 3) prefix = '      ↳ '.repeat(depth - 2);

      const siglaDisplay = item.sigla ? ` (${item.sigla})` : '';
      const hasSubs = (childrenMap.get(item.id) || []).length > 0;
      const hierBadge = hasSubs ? ' 🏛️' : '';

      result.push({
        ...item,
        display_nome: `${prefix}${item.nome}${siglaDisplay}${hierBadge}`,
        depth
      });
      traverse(item.id, depth + 1);
    }
  };

  traverse(null, 0);

  for (const item of list) {
    if (!visited.has(item.id)) {
      visited.add(item.id);
      result.push({
        ...item,
        display_nome: item.nome + (item.sigla ? ` (${item.sigla})` : ''),
        depth: 0
      });
    }
  }

  return result;
});

// Verifica se a UORG selecionada possui ao menos um Posto de Serviço próprio (distinto do próprio nome da unidade)
const unidadeSelecionadaTemPostosServico = computed(() => {
  if (!selectedUnidadeId.value) return false;
  const u = unidades.value.find(item => item.id === selectedUnidadeId.value);
  const uNomeNorm = (u?.nome || '').trim().toLowerCase();
  return todosPostos.value.some(p => {
    const pUorgId = Number(p.uorg_id || p.unidade_id);
    if (pUorgId !== Number(selectedUnidadeId.value)) return false;
    const pNomeNorm = (p.nome || '').trim().toLowerCase();
    return Boolean(pNomeNorm && pNomeNorm !== 'geral' && pNomeNorm !== uNomeNorm);
  });
});

// Verifica se o usuário atual atua como Chefia da Unidade (nível UORG/UNIDADE/SETOR na UORG ou ancestral) ou Admin/DIVGP
const isTopLevelForSelectedUnit = computed(() => {
  if (authStore.isAdmin) return true;
  if (!userScope.value || userScope.value.is_admin || userScope.value.nivel === 'DIVGP_ADMIN') {
    return true;
  }
  if (!selectedUnidadeId.value) return false;
  if (userScope.value.nivel === 'POSTO') return false;

  const u = unidades.value.find(item => item.id === selectedUnidadeId.value);
  if (!u) return false;

  const userUorgs = new Set(userScope.value.uorg_ids || userScope.value.unidade_ids || []);

  // Se o usuário é Chefe da própria UORG (nível UORG/UNIDADE/SETOR)
  if (userUorgs.has(u.id)) {
    return true;
  }

  // Se o usuário gerencia algum dos ancestrais superiores na árvore
  let currPai = u.uorg_pai;
  while (currPai) {
    if (userUorgs.has(currPai.id)) return true;
    currPai = currPai.uorg_pai;
  }

  return false;
});

// Indica se o usuário logado possui perfil Gerente da DIVGP (não Administrador do Sistema)
const isDivgpOnlyProfile = computed(() => {
  if (authStore.isSystemAdmin) return false;
  const nivel = (userScope.value?.nivel || authStore.user?.gerencia_nivel || '').toUpperCase();
  return Boolean(
    authStore.user?.is_divgp_gerente ||
    nivel === 'DIVGP_ADMIN' ||
    nivel === 'DIGP_ADMIN' ||
    authStore.isDivgp ||
    authStore.isAdmin ||
    userScope.value?.is_admin
  );
});

// Só exibe a etapa intermediária "Enviar para Revisão" se a unidade possuir Postos de Serviço
// E o usuário não for a própria Chefia da Unidade (oculto para perfil DIVGP)
const precisaEnviarParaRevisao = computed(() => {
  if (isDivgpOnlyProfile.value) return false;
  if (matrixData.value.length === 0) return false;
  if (isPostoScopedManager.value) return true;
  if (selectedPostoId.value) {
    return !isTopLevelForSelectedUnit.value || authStore.isAdmin;
  }
  if (!selectedUnidadeId.value) return false;
  if (!unidadeSelecionadaTemPostosServico.value) return false;
  return !isTopLevelForSelectedUnit.value || authStore.isAdmin;
});

// Quantidade de dias no mês selecionado
const totalDiasMes = computed(() => {
  return new Date(selectedAno.value, selectedMes.value, 0).getDate();
});

// Helper de fim de semana
const isWeekend = (dia: number) => {
  const dt = new Date(selectedAno.value, selectedMes.value - 1, dia);
  const dow = dt.getDay();
  return dow === 0 || dow === 6;
};

const getDiaSemanaSigla = (dia: number) => {
  const dt = new Date(selectedAno.value, selectedMes.value - 1, dia);
  return diasSemanaNomes[dt.getDay()];
};

const isWeekendInMes = (dia: number, mes: number, ano: number) => {
  const dt = new Date(ano, mes - 1, dia);
  const dow = dt.getDay();
  return dow === 0 || dow === 6;
};

const getDiaSemanaSiglaMes = (dia: number, mes: number, ano: number) => {
  const dt = new Date(ano, mes - 1, dia);
  return diasSemanaNomes[dt.getDay()];
};

const getUnidadeNomeDisplay = () => {
  if (!selectedUnidadeId.value) return 'Todas as Unidades';
  const u = unidades.value.find(item => item.id === selectedUnidadeId.value);
  return u ? u.nome : 'Unidade';
};

// Resumo legível dos filtros ativos para exibição no topo da tabela
const activeFiltersList = computed(() => {
  const list: { label: string; value: string; type: string }[] = [];

  // 1. Unidade
  if (selectedUnidadeId.value) {
    const u = unidades.value.find(item => item.id === selectedUnidadeId.value);
    const uNome = u ? (u.sigla ? `${u.nome} (${u.sigla})` : u.nome) : `Unidade #${selectedUnidadeId.value}`;
    const sub = incluirSubordinadas.value ? ' ' : '';
    list.push({ label: 'Unidade', value: `${uNome}${sub}`, type: 'unidade' });
  }

  // 2. Cargo / Categoria
  if (selectedCargoId.value) {
    const c = cargos.value.find(item => item.id === selectedCargoId.value);
    list.push({ label: 'Categoria', value: c ? c.nome : `Cargo #${selectedCargoId.value}`, type: 'cargo' });
  }

  // 3. Posto de Serviço
  if (selectedPostoId.value) {
    const p = todosPostos.value.find(item => item.id === selectedPostoId.value);
    list.push({ label: 'Posto', value: p ? p.nome : `Posto #${selectedPostoId.value}`, type: 'posto' });
  }

  // 4. Status da Escala
  if (selectedStatus.value && selectedStatus.value !== 'Todos') {
    const statusLabels: Record<string, string> = {
      'DIVGP_PUBLICADAS': 'Publicada (Disponibilizada para consulta)',
      'Publicada': 'Publicada (Disponibilizada para consulta)',
      'Aprovada': 'Aprovada (Aprovada para publicação)',
      'Em_Analise_DIVGP': 'Em análise DIVGP (DIVGP está analisando)',
      'Aguardando_DIVGP': 'Aguardando DIVGP (Lote encaminhado à DIVGP)',
      'Em_Revisao': 'Em revisão (Chefia da unidade está revisando)',
      'Enviada_Superior': 'Aguardando revisão (Enviada à chefia da unidade)',
      'Aguardando_Revisao': 'Aguardando revisão (Enviada à chefia da unidade)',
      'Devolvida': 'Devolvida para correção (Necessita ajuste)',
      'Devolvida_Correcao': 'Devolvida para correção (Necessita ajuste)',
      'Rascunho': 'Em elaboração (Escala sendo preenchida pelo supervisor)',
      'Em_Elaboracao': 'Em elaboração (Escala sendo preenchida pelo supervisor)',
      'Pendente': 'Sem Escala Cadastrada'
    };
    list.push({ label: 'Status', value: statusLabels[selectedStatus.value] || selectedStatus.value, type: 'status' });
  }

  // 5. Termo de Busca
  if (searchTerm.value && searchTerm.value.trim()) {
    list.push({ label: 'Busca', value: `"${searchTerm.value.trim()}"`, type: 'busca' });
  }

  return list;
});

// Helpers de Exibição dos 8 Status do Fluxo Formal de Aprovação
const getStatusDisplayLabel = (status?: string | null): string => {
  const s = (status || '').trim();
  if (s === 'Publicada') return '🟢 Publicada';
  if (s === 'Aprovada') return '🟡 Aprovada';
  if (s === 'Em_Analise_DIVGP' || s === 'Em análise DIVGP') return '💠 Em análise DIVGP';
  if (s === 'Aguardando_DIVGP' || s === 'Aguardando DIVGP') return '🔷 Aguardando DIVGP';
  if (s === 'Em_Revisao' || s === 'Em revisão') return '🟣 Em revisão';
  if (s === 'Enviada_Superior' || s === 'Enviada' || s === 'Aguardando_Revisao' || s === 'Aguardando revisão') return '🔵 Aguardando revisão';
  if (s === 'Devolvida' || s === 'Devolvida_Correcao' || s === 'Devolvida para correção') return '🟠 Devolvida para correção';
  if (s === 'Rascunho' || s === 'Em_Elaboracao' || s === 'Em elaboração') return '⚪ Em elaboração';
  return '🔴 Sem Escala';
};

const getStatusDescricao = (status?: string | null): string => {
  const s = (status || '').trim();
  if (s === 'Publicada') return 'Publicada — Escala disponibilizada para consulta';
  if (s === 'Aprovada') return 'Aprovada — Aprovada para publicação';
  if (s === 'Em_Analise_DIVGP' || s === 'Em análise DIVGP') return 'Em análise DIVGP — DIVGP está analisando';
  if (s === 'Aguardando_DIVGP' || s === 'Aguardando DIVGP') return 'Aguardando DIVGP — Lote encaminhado à DIVGP';
  if (s === 'Em_Revisao' || s === 'Em revisão') return 'Em revisão — Chefia da unidade está revisando';
  if (s === 'Enviada_Superior' || s === 'Enviada' || s === 'Aguardando_Revisao' || s === 'Aguardando revisão') return 'Aguardando revisão — Enviada à chefia da unidade';
  if (s === 'Devolvida' || s === 'Devolvida_Correcao' || s === 'Devolvida para correção') return 'Devolvida para correção — Necessita ajuste';
  if (s === 'Rascunho' || s === 'Em_Elaboracao' || s === 'Em elaboração') return 'Em elaboração — Escala sendo preenchida pelo supervisor';
  return 'Sem escala cadastrada';
};

const getStatusBadgeClass = (status?: string | null): string => {
  const s = (status || '').trim();
  if (s === 'Publicada') return 'bg-emerald-100 text-emerald-800 border-emerald-300';
  if (s === 'Aprovada') return 'bg-amber-100 text-amber-800 border-amber-300';
  if (s === 'Em_Analise_DIVGP' || s === 'Em análise DIVGP') return 'bg-cyan-100 text-cyan-900 border-cyan-300';
  if (s === 'Aguardando_DIVGP' || s === 'Aguardando DIVGP') return 'bg-indigo-100 text-indigo-800 border-indigo-300';
  if (s === 'Em_Revisao' || s === 'Em revisão') return 'bg-purple-100 text-purple-800 border-purple-300';
  if (s === 'Enviada_Superior' || s === 'Enviada' || s === 'Aguardando_Revisao' || s === 'Aguardando revisão') return 'bg-blue-100 text-blue-800 border-blue-300';
  if (s === 'Devolvida' || s === 'Devolvida_Correcao' || s === 'Devolvida para correção') return 'bg-rose-100 text-rose-800 border-rose-300';
  return 'bg-gray-100 text-gray-700 border-gray-300';
};

// Cores dos badges de sigla
const getSiglaBadgeClass = (sigla: string) => {
  const s = sigla.toUpperCase().trim();
  if (s === 'M') return 'bg-blue-100 text-blue-800 border border-blue-200';
  if (s === 'T') return 'bg-amber-100 text-amber-800 border border-amber-200';
  if (s === 'N') return 'bg-purple-100 text-purple-800 border border-purple-200';
  if (s === 'D') return 'bg-emerald-100 text-emerald-800 border border-emerald-200';
  if (s === 'ABONO' || s.startsWith('AB')) return 'bg-cyan-100 text-cyan-800 border border-cyan-300 font-bold';
  if (s === 'FE') return 'bg-rose-100 text-rose-800 border border-rose-200';
  if (s === 'FR' || s === 'FER') return 'bg-rose-100 text-rose-800 border border-rose-300 font-bold';
  if (s === 'F') return 'bg-gray-100 text-gray-700 border border-gray-200';
  if (s.includes('SN') || s.includes('SO')) return 'bg-indigo-100 text-indigo-800 border border-indigo-200';
  return 'bg-gray-100 text-gray-800 border border-gray-200';
};

// Tooltip com a descrição completa da escala e horários de início e fim (incluindo todos os locais quando alocado em 2+ locais no mesmo dia)
const getDiaTooltip = (diaItem: any): string => {
  if (!diaItem) return '';

  const sufixoOutrasAlocacoes = (): string => {
    if (Array.isArray(diaItem.todas_alocacoes_dia) && diaItem.todas_alocacoes_dia.length > 1) {
      const lista = diaItem.todas_alocacoes_dia
        .map((a: any) => `${a.sigla} em ${a.local_nome}${a.horas ? ' (' + a.horas + 'h)' : ''}`)
        .join(' + ');
      return ` · Locais no dia (${diaItem.todas_alocacoes_dia.length}): ${lista}`;
    }
    if (Array.isArray(diaItem.outras_alocacoes) && diaItem.outras_alocacoes.length > 0 && diaItem.sigla) {
      const lista = diaItem.outras_alocacoes
        .map((a: any) => `${a.sigla} em ${a.unidade_nome}${a.horas ? ' (' + a.horas + 'h)' : ''}`)
        .join(' + ');
      return ` · Também alocado em: ${lista}`;
    }
    return '';
  };
  
  if (diaItem.is_outra_unidade) {
    if (Array.isArray(diaItem.outras_alocacoes) && diaItem.outras_alocacoes.length > 1) {
      return `Múltiplos locais no dia: ${diaItem.outras_alocacoes.map((a: any) => `${a.sigla} em ${a.unidade_nome}`).join(' + ')}`;
    }
    return diaItem.descricao || `Alocado em outra unidade: ${diaItem.outra_unidade_nome || 'Unidade vinculada'} (${diaItem.outra_unidade_sigla || ''})`;
  }
  
  if (diaItem.is_ferias || diaItem.sigla === 'FE') {
    return 'Férias Regulamentares (FE)';
  }

  if (diaItem.is_feriado && !diaItem.sigla) {
    return `Feriado Oficial: ${diaItem.feriado_nome || 'Feriado'}`;
  }

  const s = diaItem.sigla?.trim();
  if (!s) {
    if (diaItem.is_feriado) return `Feriado Oficial: ${diaItem.feriado_nome || 'Feriado'}`;
    return 'Sem escala cadastrada para este dia';
  }

  const sUpper = s.toUpperCase();

  if (sUpper === 'ABONO' || sUpper.startsWith('AB')) {
    const hInfo = diaItem.horas !== undefined && diaItem.horas > 0 ? ` (${diaItem.horas}h contabilizadas conforme jornada do dia)` : ' (Carga horária conforme jornada do dia do colaborador)';
    return `ABONO - Abono ACT${hInfo}${sufixoOutrasAlocacoes()}`;
  }

  // 1. Procurar nas escalas cadastradas da instituição
  const esc = escalas.value.find(e => 
    (e.sigla && e.sigla.toUpperCase() === sUpper) || 
    (e.codigo && e.codigo.toUpperCase() === sUpper)
  );

  if (esc) {
    const desc = esc.descricao ? ` - ${esc.descricao}` : '';
    const horario = (esc.inicio_jornada && esc.fim_jornada) 
      ? ` (${formatTime(esc.inicio_jornada)} às ${formatTime(esc.fim_jornada)})` 
      : '';
    const feriadoAviso = diaItem.is_feriado ? ` · Feriado: ${diaItem.feriado_nome || 'Oficial'}` : '';
    return `${esc.sigla}${desc}${horario}${feriadoAviso}${sufixoOutrasAlocacoes()}`;
  }

  // 2. Procurar nas legendas cadastradas
  const leg = legendas.value.find(l => l.sigla && l.sigla.toUpperCase() === sUpper);
  if (leg) {
    const feriadoAviso = diaItem.is_feriado ? ` · Feriado: ${diaItem.feriado_nome || 'Oficial'}` : '';
    return `${leg.sigla} - ${leg.descricao}${feriadoAviso}${sufixoOutrasAlocacoes()}`;
  }

  // 3. Padrões conhecidos comuns do hospital
  const padroesConhecidos: Record<string, string> = {
    'F': 'Folga',
    'FR': 'Folga Feriado',
    'RC': 'Recesso',
    'FE': 'Férias Regulamentares',
    'LM': 'Licença Médica',
    'LP': 'Licença Prêmio',
    'A': 'Afastamento',
    'FJ': 'Falta Justificada',
    'M': 'Turno Manhã (07:00 às 13:00)',
    'M6': 'Turno Manhã 6h (07:00 às 13:00)',
    'T': 'Turno Tarde (13:00 às 19:00)',
    'T6': 'Turno Tarde 6h (13:00 às 19:00)',
    'N': 'Plantão Noturno 12h (19:00 às 07:00)',
    'SN': 'Serviço Noturno 12h (19:00 às 07:00)',
    'D': 'Plantão Diurno 12h (07:00 às 19:00)',
    'D6': 'Diurno 6 horas',
    'D8': 'Diurno 8 horas (08:00 às 17:00)',
    'SD': 'Serviço Diurno 12h (07:00 às 19:00)',
    'P12': 'Plantão 12h',
    'P12D': 'Plantão 12h Diurno (07:00 às 19:00)',
    'P12N': 'Plantão 12h Noturno (19:00 às 07:00)',
    'P24': 'Plantão 24h',
    '12X36': 'Plantão 12x36'
  };

  if (padroesConhecidos[sUpper]) {
    const feriadoAviso = diaItem.is_feriado ? ` · Feriado: ${diaItem.feriado_nome || 'Oficial'}` : '';
    return `${sUpper} - ${padroesConhecidos[sUpper]}${feriadoAviso}${sufixoOutrasAlocacoes()}`;
  }

  if (diaItem.descricao) {
    return `${sUpper} - ${diaItem.descricao}${sufixoOutrasAlocacoes()}`;
  }

  return `${sUpper}${sufixoOutrasAlocacoes()}`;
};

// ==========================================
// Feriados & Calendário
// ==========================================
const feriadosLista = ref<any[]>([]);
const respeitarFeriadosDiarista = ref<boolean>(true);

const feriadosMesMap = computed(() => {
  const map: Record<number, string> = {};
  feriadosLista.value.forEach(f => {
    if (f.data) {
      const parts = f.data.split('-');
      const ano = parseInt(parts[0], 10);
      const mes = parseInt(parts[1], 10);
      const dia = parseInt(parts[2], 10);
      if (ano === Number(selectedAno.value) && mes === Number(selectedMes.value)) {
        map[dia] = f.nome;
      }
    }
  });
  return map;
});

const isFeriadoOficialRegistro = (tipo?: string | null, nome?: string | null): boolean => {
  const tipoTxt = (tipo || '').trim().toLowerCase();
  const nomeTxt = (nome || '').trim().toLowerCase();
  return !tipoTxt.includes('facultativo') && !nomeTxt.includes('facultativo');
};

const feriadosOficiaisMesCriarSet = computed(() => {
  const set = new Set<number>();
  feriadosLista.value.forEach(f => {
    if (f.data && isFeriadoOficialRegistro(f.tipo, f.nome)) {
      const parts = f.data.split('-');
      const ano = parseInt(parts[0], 10);
      const mes = parseInt(parts[1], 10);
      const dia = parseInt(parts[2], 10);
      if (ano === Number(criarForm.ano) && mes === Number(criarForm.mes)) {
        set.add(dia);
      }
    }
  });
  return set;
});

const feriadosOficiaisMesCriarMap = computed(() => {
  const map: Record<number, string> = {};
  feriadosLista.value.forEach(f => {
    if (f.data && isFeriadoOficialRegistro(f.tipo, f.nome)) {
      const parts = f.data.split('-');
      const ano = parseInt(parts[0], 10);
      const mes = parseInt(parts[1], 10);
      const dia = parseInt(parts[2], 10);
      if (ano === Number(criarForm.ano) && mes === Number(criarForm.mes)) {
        map[dia] = f.nome;
      }
    }
  });
  return map;
});

const feriadosMesCriarMap = computed(() => {
  const map: Record<number, string> = {};
  feriadosLista.value.forEach(f => {
    if (f.data) {
      const parts = f.data.split('-');
      const ano = parseInt(parts[0], 10);
      const mes = parseInt(parts[1], 10);
      const dia = parseInt(parts[2], 10);
      if (ano === Number(criarForm.ano) && mes === Number(criarForm.mes)) {
        map[dia] = f.nome;
      }
    }
  });
  return map;
});

// ==========================================
// Estrutura e Dados para Visão Calendário
// ==========================================
export interface CalendarProfissionalAlocado {
  colaborador: ColaboradorGradeRow;
  sigla: string;
  is_ferias: boolean;
  is_outra_unidade: boolean;
  descricao?: string | null;
  diaItem: any;
}

export interface CalendarDayCell {
  dia: number;
  dataStr: string;
  diaSemana: number; // 0 = Dom, 6 = Sáb
  diaSemanaNome: string;
  isWeekend: boolean;
  feriadoNome: string | null;
  alocados: CalendarProfissionalAlocado[];
}

const calendarDaysGrid = computed<CalendarDayCell[]>(() => {
  const list: CalendarDayCell[] = [];
  const ano = Number(selectedAno.value);
  const mes = Number(selectedMes.value);
  const total = totalDiasMes.value;

  for (let d = 1; d <= total; d++) {
    const dt = new Date(ano, mes - 1, d);
    const dow = dt.getDay();
    const dataStr = `${ano}-${String(mes).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    const feriado = feriadosMesMap.value[d] || null;

    // Colaboradores alocados no dia `d` dentro da lista filtrada `sortedMatrixData`
    const alocados: CalendarProfissionalAlocado[] = [];
    for (const row of sortedMatrixData.value) {
      if (!row.dias || !Array.isArray(row.dias)) continue;
      const diaItem = row.dias.find(item => item.dia === d);
      if (!diaItem) continue;

      if (diaItem.sigla || diaItem.is_ferias) {
        alocados.push({
          colaborador: row,
          sigla: diaItem.sigla || 'FE',
          is_ferias: !!diaItem.is_ferias || diaItem.sigla === 'FE',
          is_outra_unidade: false,
          descricao: diaItem.descricao,
          diaItem
        });
      }
      if (Array.isArray(diaItem.outras_alocacoes) && diaItem.outras_alocacoes.length > 0) {
        for (const oa of diaItem.outras_alocacoes) {
          alocados.push({
            colaborador: row,
            sigla: oa.sigla || 'EXT',
            is_ferias: false,
            is_outra_unidade: true,
            descricao: `Alocado em ${oa.unidade_nome} (${oa.sigla})`,
            diaItem
          });
        }
      } else if (diaItem.is_outra_unidade && !diaItem.sigla) {
        alocados.push({
          colaborador: row,
          sigla: diaItem.outra_unidade_sigla || 'EXT',
          is_ferias: false,
          is_outra_unidade: true,
          descricao: diaItem.descricao,
          diaItem
        });
      }
    }

    list.push({
      dia: d,
      dataStr,
      diaSemana: dow,
      diaSemanaNome: diasSemanaNomes[dow],
      isWeekend: dow === 0 || dow === 6,
      feriadoNome: feriado,
      alocados
    });
  }

  return list;
});

// Offset de dias vazios antes do dia 1 no grid mensal do calendário
const calendarStartOffset = computed<number>(() => {
  const dt = new Date(Number(selectedAno.value), Number(selectedMes.value) - 1, 1);
  return dt.getDay(); // 0 (Domingo) a 6 (Sábado)
});

// Modal / Popup de detalhes dos profissionais de um dia no calendário
const calendarDiaDetalhes = ref<CalendarDayCell | null>(null);
const openCalendarDiaDetalhes = (diaCell: CalendarDayCell) => {
  calendarDiaDetalhes.value = diaCell;
};
const closeCalendarDiaDetalhes = () => {
  calendarDiaDetalhes.value = null;
};

// ==========================================
// Busca de Dados (API)
// ==========================================
let searchTimeout: any = null;
const onSearchInput = () => {
  clearTimeout(searchTimeout);
  searchTimeout = setTimeout(() => {
    fetchData();
  }, 350);
};

const clearSearch = () => {
  searchTerm.value = '';
  selectedDiaHighlight.value = null;
  fetchData();
};

const onPostoChange = () => {
  if (selectedPostoId.value) {
    const targetPid = Number(selectedPostoId.value);
    const foundPosto = todosPostos.value.find(p => p.id === targetPid);
    if (foundPosto) {
      const parentUorgId = foundPosto.uorg_id || foundPosto.unidade_id;
      if (parentUorgId) {
        selectedUnidadeId.value = parentUorgId;
      }
    }
  }

  // Se o cargo previamente selecionado não existir no novo posto selecionado, reseta
  if (selectedCargoId.value) {
    const aindaExisteCargo = sortedCargos.value.some(c => c.id === selectedCargoId.value);
    if (!aindaExisteCargo) {
      selectedCargoId.value = undefined;
    }
  }

  fetchData();
};

const onUnidadeChange = () => {
  // Se o posto previamente selecionado não pertence aos postos filtrados da nova unidade, reseta
  if (selectedPostoId.value) {
    const aindaExiste = postosFiltrados.value.some(p => p.id === selectedPostoId.value);
    if (!aindaExiste) {
      selectedPostoId.value = undefined;
    }
  }

  // Se o cargo previamente selecionado não pertence aos cargos da nova unidade, reseta
  if (selectedCargoId.value) {
    const aindaExisteCargo = sortedCargos.value.some(c => c.id === selectedCargoId.value);
    if (!aindaExisteCargo) {
      selectedCargoId.value = undefined;
    }
  }

  fetchData();
};

const clearFilters = () => {
  const allowedIds = userScope.value?.uorg_ids || userScope.value?.unidade_ids;
  if (!authStore.isAdmin && userScope.value && !userScope.value.is_admin && allowedIds && allowedIds.length > 0) {
    selectedUnidadeId.value = allowedIds[0];
  } else {
    selectedUnidadeId.value = undefined;
  }
  selectedCargoId.value = undefined;
  const allowedPostos = userScope.value?.posto_ids || [];
  if (!authStore.isAdmin && userScope.value?.nivel === 'POSTO' && allowedPostos.length === 1) {
    selectedPostoId.value = allowedPostos[0];
  } else {
    selectedPostoId.value = undefined;
  }
  selectedStatus.value = 'Todos';
  searchTerm.value = '';
  selectedDiaHighlight.value = null;
  clearSavedGradeFilters();
  fetchData();
};

const fetchData = async () => {
  loading.value = true;
  try {
    const isDivgp = selectedStatus.value === 'DIVGP_PUBLICADAS';
    const statusParam = (selectedStatus.value !== 'Todos' && !isDivgp) ? selectedStatus.value : undefined;

    const [matrixRes, indRes] = await Promise.all([
      gradeService.getMatrix({
        mes: selectedMes.value,
        ano: selectedAno.value,
        unidade_id: selectedUnidadeId.value,
        incluir_subordinadas: selectedUnidadeId.value ? incluirSubordinadas.value : false,
        cargo_id: selectedCargoId.value,
        posto_id: selectedPostoId.value,
        search: searchTerm.value || undefined,
        status: statusParam,
        apenas_publicadas: isDivgp
      }),
      gradeService.getIndicators({
        mes: selectedMes.value,
        ano: selectedAno.value,
        unidade_id: selectedUnidadeId.value,
        incluir_subordinadas: selectedUnidadeId.value ? incluirSubordinadas.value : false,
        cargo_id: selectedCargoId.value,
        posto_id: selectedPostoId.value,
        search: searchTerm.value || undefined
      })
    ]);

    matrixData.value = matrixRes;

    // Se houver filtros adicionais ativos (como status, cargo, posto ou busca), 
    // garantir que os indicadores reflitam exatamente o universo dos colaboradores exibidos
    if (statusParam || isDivgp) {
      indicators.total_colaboradores = matrixRes.length;
      indicators.total_ferias = matrixRes.filter(r => r.is_ferias_mes || r.dias?.some(d => d.is_ferias || d.sigla === 'FE')).length;
      indicators.total_multiplas_lotacoes = matrixRes.filter(r => r.has_multiple_lotacoes || (r.total_lotacoes && r.total_lotacoes > 1)).length;
    } else {
      indicators.total_colaboradores = indRes.total_colaboradores;
      indicators.total_ferias = indRes.total_ferias;
      indicators.total_multiplas_lotacoes = indRes.total_multiplas_lotacoes;
    }
    indicators.total_inconsistencias = matrixRes.filter(
      r => r.grade_id && (r.ultrapassou_carga_horaria || (r.incompleta_carga_horaria && !r.tem_justificativa))
    ).length;
  } catch (error) {
    console.error('Erro ao buscar dados da grade:', error);
  } finally {
    loading.value = false;
    syncScrollWidth();
  }
};

const enviarSuperiorSingleGrade = async (gradeId: number) => {
  if (!confirm('Deseja enviar esta escala para revisão da chefia da unidade (Status: Aguardando revisão)?')) return;
  try {
    await gradeService.enviarSuperior(gradeId);
    showToast('Escala enviada para revisão da chefia da unidade com sucesso!');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao enviar para revisão: ' + (err.response?.data?.detail || err.message));
  }
};

// ==========================================
// CONTROLE DE ENVIO POR LOTE, DEVOLUÇÃO E HISTÓRICO
// ==========================================
const showLoteModal = ref(false);
const loteModalTipo = ref<'REVISAO' | 'DIVGP' | 'PUBLICAR'>('DIVGP');
const loadingResumoLote = ref(false);
const enviandoLote = ref(false);
const loteError = ref('');
const loteForcarIncompleto = ref(false);
const loteApenasCorretas = ref(false);
const loteJustificativa = ref('');
const resumoLoteData = ref<ResumoLoteUnidade | null>(null);

const prontasEnvioModalLista = computed(() => {
  if (!resumoLoteData.value) return [];
  if (loteModalTipo.value === 'DIVGP' || loteModalTipo.value === 'REVISAO') {
    return resumoLoteData.value.prontas_envio_divgp ?? resumoLoteData.value.prontas_envio ?? [];
  }
  return resumoLoteData.value.prontas_envio ?? [];
});

const qtdProntasEnvioModal = computed(() => prontasEnvioModalLista.value.length);

const possuiPendenciasOuFaltantesLote = computed(() => {
  if (!resumoLoteData.value) return false;
  return (
    (resumoLoteData.value.total_divergentes_ch ?? 0) > 0 ||
    (resumoLoteData.value.total_pendencias_impeditivas ?? 0) > 0 ||
    (resumoLoteData.value.total_sem_escala ?? 0) > 0
  );
});

const isModoPostoInformativo = computed(() => {
  return Boolean(resumoLoteData.value?.modo_posto_informativo || isPostoScopedManager.value);
});

const podeUsarApenasCorretas = computed(() => {
  const temPendImpeditiva = (resumoLoteData.value?.pendencias_impeditivas?.length ?? resumoLoteData.value?.total_pendencias_impeditivas ?? 0) > 0;
  if (isModoPostoInformativo.value && !temPendImpeditiva) return false;
  return (
    (loteModalTipo.value === 'DIVGP' || loteModalTipo.value === 'REVISAO') &&
    (possuiPendenciasOuFaltantesLote.value || temPendImpeditiva) &&
    qtdProntasEnvioModal.value > 0
  );
});

const loteSubmitDisabled = computed(() => {
  if (enviandoLote.value || !resumoLoteData.value) return true;
  const qtdPendImpeditivas = resumoLoteData.value.pendencias_impeditivas?.length ?? resumoLoteData.value.total_pendencias_impeditivas ?? 0;
  if (loteApenasCorretas.value && (loteModalTipo.value === 'DIVGP' || loteModalTipo.value === 'REVISAO')) {
    return qtdProntasEnvioModal.value === 0;
  }
  if (isModoPostoInformativo.value) {
    if (qtdPendImpeditivas > 0) return true;
    return qtdProntasEnvioModal.value === 0;
  }
  if (qtdProntasEnvioModal.value === 0) return true;
  if (qtdPendImpeditivas > 0) return true;
  if (resumoLoteData.value.total_divergentes_ch > 0 && !(loteModalTipo.value !== 'REVISAO' && authStore.isAdmin)) {
    return true;
  }
  if (resumoLoteData.value.total_sem_escala > 0 && (!loteForcarIncompleto.value || loteJustificativa.value.trim().length < 3)) {
    return true;
  }
  return false;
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

const getRastreabilidadeTooltip = (row: ColaboradorGradeRow): string => {
  const parts: string[] = [getStatusDescricao(row.grade_status)];
  if (row.enviado_por) {
    parts.push(`Enviado por: ${row.enviado_por}${row.data_envio ? ' em ' + formatDateTimeBR(row.data_envio) : ''}`);
  }
  if (row.revisado_por) {
    parts.push(`Revisado por: ${row.revisado_por}${row.data_revisao ? ' em ' + formatDateTimeBR(row.data_revisao) : ''}`);
  }
  if (row.aprovado_por) {
    parts.push(`Aprovado por: ${row.aprovado_por}${row.data_aprovacao ? ' em ' + formatDateTimeBR(row.data_aprovacao) : ''}`);
  }
  if (row.publicado_por) {
    parts.push(`Publicado por: ${row.publicado_por}${row.data_publicacao ? ' em ' + formatDateTimeBR(row.data_publicacao) : ''}`);
  }
  if (row.devolvido_por) {
    parts.push(`Devolvido por: ${row.devolvido_por}${row.data_devolucao ? ' em ' + formatDateTimeBR(row.data_devolucao) : ''}`);
  }
  if (row.justificativa_devolucao) {
    parts.push(`Justificativa Devolução: ${row.justificativa_devolucao}`);
  } else if (row.observacao) {
    parts.push(`Obs: ${row.observacao}`);
  }
  return parts.join(' · ');
};

const getCurrentBatchFilters = () => {
  const isDivgp = selectedStatus.value === 'DIVGP_PUBLICADAS';
  const statusParam = (selectedStatus.value !== 'Todos' && !isDivgp) ? selectedStatus.value : undefined;
  return {
    posto_id: selectedPostoId.value ? Number(selectedPostoId.value) : undefined,
    cargo_id: selectedCargoId.value ? Number(selectedCargoId.value) : undefined,
    status: statusParam,
    apenas_publicadas: isDivgp,
    search: searchTerm.value.trim() || undefined,
    incluir_subordinadas: selectedUnidadeId.value ? incluirSubordinadas.value : false
  };
};

const openControleLoteModal = async (tipo: 'REVISAO' | 'DIVGP' | 'PUBLICAR') => {
  if (!selectedUnidadeId.value && !authStore.isAdmin && !selectedPostoId.value) {
    alert('Selecione uma Unidade / UORG específica para prosseguir com o envio do lote.');
    return;
  }
  loteModalTipo.value = tipo;
  loteError.value = '';
  loteForcarIncompleto.value = false;
  loteApenasCorretas.value = false;
  loteJustificativa.value = '';
  resumoLoteData.value = null;
  showLoteModal.value = true;
  loadingResumoLote.value = true;
  try {
    const filtrosAtuais = getCurrentBatchFilters();
    resumoLoteData.value = await gradeService.getResumoLote(
      selectedUnidadeId.value ? Number(selectedUnidadeId.value) : undefined,
      Number(selectedMes.value),
      Number(selectedAno.value),
      filtrosAtuais
    );
  } catch (err: any) {
    loteError.value = err.response?.data?.detail || 'Erro ao carregar diagnóstico do lote com os filtros selecionados.';
  } finally {
    loadingResumoLote.value = false;
  }
};

const confirmarEnvioLote = async () => {
  if (!resumoLoteData.value) return;
  loteError.value = '';
  enviandoLote.value = true;
  try {
    const filtrosAtuais = getCurrentBatchFilters();
    const opts = {
      forcar_envio_incompleto: loteForcarIncompleto.value,
      apenas_corretas: loteApenasCorretas.value,
      justificativa_lote: loteJustificativa.value.trim() || undefined,
      ...filtrosAtuais
    };
    const unidadeIdParam = selectedUnidadeId.value ? Number(selectedUnidadeId.value) : undefined;
    let res: any;
    if (loteModalTipo.value === 'REVISAO') {
      res = await gradeService.enviarLoteSuperior(
        unidadeIdParam,
        Number(selectedMes.value),
        Number(selectedAno.value),
        opts
      );
    } else if (loteModalTipo.value === 'DIVGP') {
      res = await gradeService.enviarLoteDivgp(
        unidadeIdParam,
        Number(selectedMes.value),
        Number(selectedAno.value),
        opts
      );
    } else {
      res = await gradeService.publishAllInUnit(
        unidadeIdParam,
        Number(selectedMes.value),
        Number(selectedAno.value),
        opts
      );
    }
    showLoteModal.value = false;
    showToast(res.message || 'Lote processado com sucesso!');
    await fetchData();
  } catch (err: any) {
    loteError.value = err.response?.data?.detail || err.message || 'Erro ao processar envio do lote.';
  } finally {
    enviandoLote.value = false;
  }
};

const enviarLoteSuperior = async () => {
  await openControleLoteModal('REVISAO');
};

const iniciarRevisaoSingleGrade = async (gradeId: number) => {
  try {
    await gradeService.iniciarRevisao(gradeId);
    showToast('Status atualizado para: Em revisão (Chefia da unidade está revisando)');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao iniciar revisão: ' + (err.response?.data?.detail || err.message));
  }
};

const enviarDivgpSingleGrade = async (gradeId: number) => {
  if (!confirm('Deseja encaminhar esta escala revisada para a DIVGP (Status: Aguardando DIVGP)?')) return;
  try {
    await gradeService.enviarDivgp(gradeId);
    showToast('Escala encaminhada à DIVGP com sucesso (Status: Aguardando DIVGP)!');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao encaminhar escala à DIVGP: ' + (err.response?.data?.detail || err.message));
  }
};

const enviarLoteDivgpUnidade = async () => {
  await openControleLoteModal('DIVGP');
};

const iniciarAnaliseDivgpSingleGrade = async (gradeId: number) => {
  try {
    await gradeService.iniciarAnaliseDivgp(gradeId);
    showToast('Status atualizado para: Em análise DIVGP');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao iniciar análise DIVGP: ' + (err.response?.data?.detail || err.message));
  }
};

const aprovarSingleGrade = async (gradeId: number) => {
  if (!confirm('Deseja aprovar esta escala para publicação (Status: Aprovada)?')) return;
  try {
    await gradeService.aprovarGrade(gradeId);
    showToast('Escala aprovada para publicação com sucesso!');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao aprovar escala: ' + (err.response?.data?.detail || err.message));
  }
};

// Modal de Devolução com Justificativa Obrigatória (individual ou em lote pela DIVGP)
const showDevolverModal = ref(false);
const devolverLoteMode = ref(false);
const devolverTargetRow = ref<ColaboradorGradeRow | null>(null);
const devolverMotivoInput = ref('');
const devolverError = ref('');
const devolvendoGrade = ref(false);

const gradesElegiveisDevolucaoDivgp = computed(() => {
  return sortedMatrixData.value.filter(
    row => row.grade_id && ['Aguardando_DIVGP', 'Em_Analise_DIVGP', 'Aprovada'].includes(row.grade_status)
  );
});

const openDevolverModal = (row: ColaboradorGradeRow) => {
  devolverLoteMode.value = false;
  devolverTargetRow.value = row;
  devolverMotivoInput.value = '';
  devolverError.value = '';
  showDevolverModal.value = true;
};

const openDevolverLoteModal = () => {
  devolverLoteMode.value = true;
  devolverTargetRow.value = null;
  devolverMotivoInput.value = '';
  devolverError.value = gradesElegiveisDevolucaoDivgp.value.length === 0
    ? 'Nenhuma escala exibida nos filtros atuais está aguardando avaliação da DIVGP (Aguardando DIVGP, Em análise DIVGP ou Aprovada) para ser devolvida à unidade.'
    : '';
  showDevolverModal.value = true;
};

const confirmarDevolucaoGrade = async () => {
  if (devolverMotivoInput.value.trim().length < 3) {
    devolverError.value = 'Informe a justificativa de devolução (mínimo de 3 caracteres).';
    return;
  }
  devolvendoGrade.value = true;
  devolverError.value = '';
  try {
    if (devolverLoteMode.value) {
      const ids = gradesElegiveisDevolucaoDivgp.value
        .map(r => Number(r.grade_id))
        .filter(id => Number.isFinite(id) && id > 0);
      if (ids.length === 0) {
        devolverError.value = 'Nenhuma escala elegível encontrada para devolução em lote.';
        return;
      }
      const res = await divgpService.alterarStatusLote(ids, 'Devolvida', devolverMotivoInput.value.trim());
      showDevolverModal.value = false;
      showToast(res.message || `${res.atualizadas ?? ids.length} escala(s) devolvida(s) para revisão na unidade!`);
      await fetchData();
    } else {
      if (!devolverTargetRow.value?.grade_id) return;
      await gradeService.devolverGrade(devolverTargetRow.value.grade_id, devolverMotivoInput.value.trim());
      showDevolverModal.value = false;
      showToast('Escala devolvida para correção com justificativa registrada!');
      await fetchData();
    }
  } catch (err: any) {
    devolverError.value = err.response?.data?.detail || err.message || 'Erro ao devolver escala(s).';
  } finally {
    devolvendoGrade.value = false;
  }
};

// =========================================================================
// IMPRESSÃO / EXPORTAÇÃO PDF DA ESCALA SELECIONADA (A4 PAISAGEM)
// =========================================================================
const imprimirEscalaSelecionada = (rowsOverride?: ColaboradorGradeRow[]) => {
  const rows = rowsOverride && rowsOverride.length > 0 ? rowsOverride : sortedMatrixData.value;
  if (!rows || rows.length === 0) return;

  const escapeHtml = (value?: string | number | null): string => {
    if (value === null || value === undefined) return '';
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  };

  const getStatusTextoLimpo = (status?: string | null): string => {
    const s = (status || '').trim();
    const map: Record<string, string> = {
      Publicada: 'Publicada',
      Aprovada: 'Aprovada',
      Em_Analise_DIVGP: 'Em análise DIVGP',
      Aguardando_DIVGP: 'Aguardando DIVGP',
      Em_Revisao: 'Em revisão',
      Enviada_Superior: 'Aguardando revisão',
      Aguardando_Revisao: 'Aguardando revisão',
      Enviada: 'Aguardando revisão',
      Devolvida: 'Devolvida',
      Devolvida_Correcao: 'Devolvida',
      Rascunho: 'Em elaboração',
      Em_Elaboracao: 'Em elaboração',
      Pendente: 'Sem escala'
    };
    return map[s] || s || 'Sem escala';
  };

  const getDescricaoLegendaPrint = (sigla: string): string => {
    const s = sigla.trim().toUpperCase();
    if (s === 'FE') return 'Férias Regulamentares';
    if (s === 'FR') return 'Feriado Oficial';
    if (s === 'FD') return 'Feriado com dispensa do labor';
    if (s === 'RC') return 'Recesso';
    if (s === 'F') return 'Folga';
    if (s === 'ABONO') return 'Abono (Carga horária do dia)';
    const esc = escalas.value.find(
      (e: any) => (e.sigla || '').trim().toUpperCase() === s || (e.codigo || '').trim().toUpperCase() === s
    );
    if (esc) {
      const ini = esc.inicio_jornada ? String(esc.inicio_jornada).slice(0, 5) : '';
      const fim = esc.fim_jornada ? String(esc.fim_jornada).slice(0, 5) : '';
      const horario = ini && fim ? ` (${ini} às ${fim})` : '';
      return `${esc.descricao || esc.nome || s}${horario}`;
    }
    const leg = legendas.value.find((l: any) => (l.sigla || '').trim().toUpperCase() === s);
    if (leg) return leg.descricao || leg.nome || s;
    return s;
  };

  const numDias = totalDiasMes.value;
  const mesNome = mesesNomes[selectedMes.value - 1] || String(selectedMes.value);
  const anoVal = selectedAno.value;

  const unidadeObj = selectedUnidadeId.value
    ? unidades.value.find((u: any) => Number(u.id) === Number(selectedUnidadeId.value))
    : null;
  const unidadeTitulo = unidadeObj
    ? `${unidadeObj.nome}${unidadeObj.sigla ? ` (${unidadeObj.sigla})` : ''}`
    : 'Todas as Unidades Autorizadas';

  const postoObj = selectedPostoId.value
    ? todosPostos.value.find((p: any) => Number(p.id) === Number(selectedPostoId.value))
    : null;
  const cargoObj = selectedCargoId.value
    ? cargos.value.find((c: any) => Number(c.id) === Number(selectedCargoId.value))
    : null;

  const filtrosPartes: string[] = [unidadeTitulo];
  if (postoObj) filtrosPartes.push(`Posto: ${postoObj.nome}`);
  if (cargoObj) filtrosPartes.push(`Categoria: ${cargoObj.nome}`);
  if (selectedStatus.value && selectedStatus.value !== 'Todos') {
    filtrosPartes.push(`Status: ${getStatusTextoLimpo(selectedStatus.value)}`);
  }
  if (rowsOverride && rowsOverride.length === 1) {
    filtrosPartes.push(`Colaborador: ${rowsOverride[0].nome}`);
  }

  let headersDiasHtml = '';
  for (let d = 1; d <= numDias; d++) {
    const wk = isWeekend(d);
    headersDiasHtml += `<th style="background:${wk ? '#e2e8f0' : '#f8fafc'}; padding:3px 1px; text-align:center; font-size:8.5px; border:1px solid #cbd5e1;">${d}<br/><span style="font-weight:normal; font-size:7.5px;">${escapeHtml(getDiaSemanaSigla(d))}</span></th>`;
  }

  const siglasUsadas = new Set<string>();
  let rowsHtml = '';

  rows.forEach((row) => {
    const diasMap = new Map<number, any>();
    (row.dias || []).forEach((d: any) => diasMap.set(Number(d.dia), d));

    let diasCells = '';
    for (let d = 1; d <= numDias; d++) {
      const item = diasMap.get(d);
      const wk = isWeekend(d);
      const sigla = item?.sigla ? String(item.sigla).trim() : '';
      const val = sigla || (item?.is_ferias ? 'FE' : (item?.is_feriado ? 'FR' : '-'));
      if (sigla) siglasUsadas.add(sigla.toUpperCase());
      else if (item?.is_ferias) siglasUsadas.add('FE');
      else if (item?.is_feriado) siglasUsadas.add('FR');

      const extras = Array.isArray(item?.outras_alocacoes) && item.outras_alocacoes.length > 0
        ? `<div style="font-size:7px; color:#0f766e; margin-top:1px;">${item.outras_alocacoes.map((o: any) => escapeHtml(o.sigla)).join('/')}</div>`
        : '';

      const bg = item?.is_ferias
        ? '#ffe4e6'
        : (item?.is_feriado && !sigla ? '#fef2f2' : (wk ? '#f1f5f9' : '#ffffff'));

      diasCells += `<td style="background:${bg}; padding:2px 1px; text-align:center; font-size:8.5px; font-weight:bold; border:1px solid #cbd5e1;">${escapeHtml(val)}${extras}</td>`;
    }

    const chEscalado = row.total_horas_escaladas ?? 0;
    const chInformada = row.carga_horaria_informada ? ` / ${row.carga_horaria_informada}h` : '';
    const postoInfo = row.posto_nome && row.posto_nome !== 'Geral' ? ` (${row.posto_nome})` : '';

    rowsHtml += `
      <tr>
        <td style="padding:3px 5px; font-size:9px; border:1px solid #cbd5e1; white-space:nowrap;">
          <b>${escapeHtml(row.matricula)} - ${escapeHtml(row.nome)}</b><br/>
          <span style="font-size:8px; color:#475569;">${escapeHtml(row.cargo || '-')}${escapeHtml(postoInfo)}${row.vinculo ? ` · ${escapeHtml(row.vinculo)}` : ''}</span>
        </td>
        ${diasCells}
        <td style="padding:3px; text-align:center; font-size:8.5px; font-weight:bold; border:1px solid #cbd5e1; white-space:nowrap;">
          ${escapeHtml(chEscalado)}h<span style="font-weight:normal; color:#64748b; font-size:7.5px;">${escapeHtml(chInformada)}</span>
        </td>
        <td style="padding:3px 4px; text-align:center; font-size:8px; border:1px solid #cbd5e1; white-space:nowrap;">
          ${escapeHtml(getStatusTextoLimpo(row.grade_status))}
        </td>
      </tr>
    `;
  });

  const legendasHtml = Array.from(siglasUsadas)
    .sort()
    .map(
      (s) =>
        `<span style="display:inline-block; margin-right:8px; margin-bottom:4px; padding:2px 6px; border:1px solid #cbd5e1; border-radius:4px; font-size:8px; background:#f8fafc;"><b>${escapeHtml(s)}</b>: ${escapeHtml(getDescricaoLegendaPrint(s))}</span>`
    )
    .join('');

  const usuarioEmissao = authStore.user?.username || '';
  const dataEmissao = new Date().toLocaleString('pt-BR');

  const htmlDoc = `
    <!DOCTYPE html>
    <html lang="pt-BR">
    <head>
      <meta charset="UTF-8" />
      <title>HC Escalas - ${escapeHtml(unidadeTitulo)} - ${escapeHtml(mesNome)}/${anoVal}</title>
      <style>
        @page { size: A4 landscape; margin: 10mm; }
        * { -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }
        body { font-family: Arial, Helvetica, sans-serif; color: #0f172a; margin: 0; padding: 12px; position: relative; }
        .watermark-rascunho {
          position: fixed;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%) rotate(-30deg);
          font-size: 110px;
          font-weight: 900;
          letter-spacing: 14px;
          color: rgba(185, 28, 28, 0.13);
          text-transform: uppercase;
          pointer-events: none;
          user-select: none;
          white-space: nowrap;
          z-index: 9999;
        }
        .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1e3a8a; padding-bottom: 8px; margin-bottom: 10px; gap: 12px; position: relative; z-index: 1; }
        .title { font-size: 13.5px; font-weight: bold; color: #1e3a8a; }
        .subtitle { font-size: 10.5px; color: #334155; margin-top: 2px; }
        .meta { text-align: right; font-size: 9.5px; color: #334155; white-space: nowrap; }
        table { width: 100%; border-collapse: collapse; margin-bottom: 10px; position: relative; z-index: 1; }
        .legend-box { border-top: 1px solid #cbd5e1; padding-top: 8px; margin-top: 8px; font-size: 8.5px; position: relative; z-index: 1; }
        @media print { .no-print { display: none !important; } body { padding: 0; } }
      </style>
    </head>
    <body>
      <div class="watermark-rascunho">RASCUNHO</div>
      <div class="no-print" style="margin-bottom:12px; padding:8px 12px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:8px; display:flex; justify-content:space-between; align-items:center;">
        <span style="font-size:12px; color:#1e3a8a;"><b>Impressão da Escala Selecionada (Rascunho)</b> — Selecione sua impressora ou "Salvar como PDF" (A4 Paisagem).</span>
        <button onclick="window.print()" style="background:#1d4ed8; color:white; border:none; padding:6px 14px; border-radius:6px; font-weight:bold; cursor:pointer;">Imprimir / Salvar PDF</button>
      </div>
      <div class="header">
        <div>
          <div class="title">HOSPITAL DAS CLÍNICAS DA UFPE / EBSERH — DIVISÃO DE GESTÃO DE PESSOAS (DIVGP)</div>
          <div class="subtitle">HC Escalas · <b>${escapeHtml(filtrosPartes.join(' · '))}</b></div>
        </div>
        <div class="meta">
          <div><b>Competência: ${escapeHtml(mesNome)} / ${anoVal}</b> · ${rows.length} colaborador(es)</div>
          <div>Emitido em: ${escapeHtml(dataEmissao)}${usuarioEmissao ? ` · por ${escapeHtml(usuarioEmissao)}` : ''}</div>
          <div style="color:#b91c1c; font-weight:bold;">DOCUMENTO DE CONFERÊNCIA — RASCUNHO</div>
        </div>
      </div>
      <table>
        <thead>
          <tr>
            <th style="background:#f8fafc; padding:4px 5px; text-align:left; font-size:9px; border:1px solid #cbd5e1;">Profissional (SIAPE · Nome · Cargo · Posto)</th>
            ${headersDiasHtml}
            <th style="background:#f8fafc; padding:4px; text-align:center; font-size:9px; border:1px solid #cbd5e1;">CH</th>
            <th style="background:#f8fafc; padding:4px; text-align:center; font-size:9px; border:1px solid #cbd5e1;">Status</th>
          </tr>
        </thead>
        <tbody>
          ${rowsHtml}
        </tbody>
      </table>
      ${legendasHtml ? `<div class="legend-box"><div style="font-weight:bold; margin-bottom:4px;">LEGENDA DE CÓDIGOS DE ESCALA E TURNOS:</div><div>${legendasHtml}</div></div>` : ''}
    </body>
    </html>
  `;

  const printWin = window.open('', '_blank', 'width=1200,height=800');
  if (printWin) {
    printWin.document.open();
    printWin.document.write(htmlDoc);
    printWin.document.close();
    setTimeout(() => {
      printWin.focus();
      printWin.print();
    }, 350);
  } else {
    window.print();
  }
};

// Modal de Histórico de Movimentações
const showHistoricoModal = ref(false);
const loadingHistorico = ref(false);
const historicoLista = ref<GradeMovimentacaoItem[]>([]);
const historicoModalTitulo = ref('Histórico de Movimentações');
const historicoModalSubtitulo = ref('');
const historicoTargetRow = ref<ColaboradorGradeRow | null>(null);

const openHistoricoGradeModal = async (row: ColaboradorGradeRow) => {
  if (!row.grade_id) return;
  historicoTargetRow.value = row;
  historicoModalTitulo.value = `Histórico de Movimentações · ${row.nome}`;
  historicoModalSubtitulo.value = `SIAPE: ${row.matricula} · ${row.cargo} · ${mesesNomes[selectedMes.value - 1]}/${selectedAno.value}`;
  historicoLista.value = [];
  showHistoricoModal.value = true;
  loadingHistorico.value = true;
  try {
    historicoLista.value = await gradeService.getHistoricoGrade(row.grade_id);
  } catch (err) {
    console.error('Erro ao buscar histórico da escala:', err);
  } finally {
    loadingHistorico.value = false;
  }
};

const openHistoricoLoteModal = async () => {
  if (!selectedUnidadeId.value) return;
  historicoTargetRow.value = null;
  historicoModalTitulo.value = `Histórico de Movimentações do Lote · ${getUnidadeNomeDisplay()}`;
  historicoModalSubtitulo.value = `Período: ${mesesNomes[selectedMes.value - 1]} / ${selectedAno.value}`;
  historicoLista.value = [];
  showHistoricoModal.value = true;
  loadingHistorico.value = true;
  try {
    historicoLista.value = await gradeService.getHistoricoLote(
      Number(selectedUnidadeId.value),
      Number(selectedMes.value),
      Number(selectedAno.value)
    );
  } catch (err) {
    console.error('Erro ao buscar histórico do lote da unidade:', err);
  } finally {
    loadingHistorico.value = false;
  }
};

const publishSingleGrade = async (gradeId: number) => {
  if (!confirm('Deseja publicar esta escala como oficial para consulta (Status: Publicada)? Após publicada ela ficará bloqueada para alterações pelo gestor local.')) return;
  try {
    await gradeService.publishGrade(gradeId);
    showToast('Escala publicada e disponibilizada para consulta com sucesso!');
    await fetchData();
  } catch (err: any) {
    alert('Erro ao publicar escala: ' + (err.response?.data?.detail || err.message));
  }
};

const publishAllUnidade = async () => {
  await openControleLoteModal('PUBLICAR');
};

const hasGradesPublicadasNaUnidade = computed(() => {
  return matrixData.value.some(r => r.grade_status === 'Publicada');
});

// ==========================================
// CENTRAL DE FÉRIAS (FONTE ÚNICA, DIVGP E IMPORTAÇÃO CONTROLADA)
// ==========================================
const showCentralFeriasModal = ref(false);
const centralFeriasTab = ref<'fonte_unica' | 'importacao'>('fonte_unica');
const loadingCentralFerias = ref(false);
const feriasConsolidadoLista = ref<FeriasConsolidadoItem[]>([]);
const centralFeriasSearch = ref('');
const centralFeriasApenasMesAtual = ref(true);
const centralFeriasEditId = ref<number | null>(null);
const centralFeriasError = ref('');
const salvandoCentralFerias = ref(false);
const sincronizandoFerias = ref(false);

const centralFeriasForm = reactive({
  funcionario_id: 0,
  data_inicio: '',
  data_fim: '',
  origem_dados: 'CADASTRO_DIVGP',
  observacao: ''
});

const funcionariosOrdenadosCentralFerias = computed(() => {
  return [...todosFuncionarios.value].sort((a, b) =>
    (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' })
  );
});

const carregarFeriasConsolidado = async () => {
  loadingCentralFerias.value = true;
  try {
    feriasConsolidadoLista.value = await gradeService.getFeriasConsolidado({
      mes: centralFeriasApenasMesAtual.value ? selectedMes.value : undefined,
      ano: centralFeriasApenasMesAtual.value ? selectedAno.value : undefined,
      uorg_id: selectedUnidadeId.value,
      search: centralFeriasSearch.value.trim() || undefined
    });
  } catch (err) {
    console.error('Erro ao carregar Fonte Única de Férias:', err);
  } finally {
    loadingCentralFerias.value = false;
  }
};

const openCentralFeriasModal = async (funcionarioIdPreselecionado?: number) => {
  centralFeriasError.value = '';
  centralFeriasEditId.value = null;
  centralFeriasTab.value = 'fonte_unica';
  if (funcionarioIdPreselecionado) {
    centralFeriasForm.funcionario_id = Number(funcionarioIdPreselecionado);
  } else {
    centralFeriasForm.funcionario_id = 0;
  }
  const mStr = String(selectedMes.value).padStart(2, '0');
  centralFeriasForm.data_inicio = `${selectedAno.value}-${mStr}-01`;
  centralFeriasForm.data_fim = `${selectedAno.value}-${mStr}-15`;
  centralFeriasForm.origem_dados = 'CADASTRO_DIVGP';
  centralFeriasForm.observacao = '';
  showCentralFeriasModal.value = true;
  await carregarFeriasConsolidado();
};

const iniciarEdicaoCentralFerias = (fer: FeriasConsolidadoItem) => {
  centralFeriasEditId.value = fer.id;
  centralFeriasForm.funcionario_id = fer.funcionario_id;
  centralFeriasForm.data_inicio = fer.data_inicio.substring(0, 10);
  centralFeriasForm.data_fim = fer.data_fim.substring(0, 10);
  centralFeriasForm.origem_dados = fer.origem_dados || 'CADASTRO_DIVGP';
  centralFeriasForm.observacao = fer.observacao || '';
  centralFeriasError.value = '';
};

const cancelarEdicaoCentralFerias = () => {
  centralFeriasEditId.value = null;
  centralFeriasForm.funcionario_id = 0;
  centralFeriasForm.observacao = '';
  centralFeriasError.value = '';
};

const salvarFeriasCentral = async () => {
  centralFeriasError.value = '';
  if (!centralFeriasForm.funcionario_id) {
    centralFeriasError.value = 'Selecione o colaborador.';
    return;
  }
  if (!centralFeriasForm.data_inicio || !centralFeriasForm.data_fim) {
    centralFeriasError.value = 'Informe a data inicial e a data final das férias.';
    return;
  }
  if (centralFeriasForm.data_inicio > centralFeriasForm.data_fim) {
    centralFeriasError.value = 'A data inicial não pode ser maior que a data final.';
    return;
  }
  salvandoCentralFerias.value = true;
  try {
    const payload = {
      data_inicio: centralFeriasForm.data_inicio,
      data_fim: centralFeriasForm.data_fim,
      origem_dados: centralFeriasForm.origem_dados,
      observacao: centralFeriasForm.observacao || undefined
    };
    if (centralFeriasEditId.value) {
      await api.put(`/api/funcionarios/${centralFeriasForm.funcionario_id}/ferias/${centralFeriasEditId.value}`, payload);
      showToast('Período de férias atualizado e refletido automaticamente na escala!');
    } else {
      await api.post(`/api/funcionarios/${centralFeriasForm.funcionario_id}/ferias`, payload);
      showToast('Férias registradas na Fonte Única e sincronizadas automaticamente na escala!');
    }
    cancelarEdicaoCentralFerias();
    await Promise.all([carregarFeriasConsolidado(), fetchAuxiliaryData(), fetchData()]);
  } catch (err: any) {
    centralFeriasError.value = err.response?.data?.detail || 'Erro ao salvar período de férias.';
  } finally {
    salvandoCentralFerias.value = false;
  }
};

const excluirFeriasCentral = async (fer: FeriasConsolidadoItem) => {
  if (!confirm(`Deseja remover o período de férias de ${fer.nome} (${formatDateBR(fer.data_inicio)} a ${formatDateBR(fer.data_fim)})? Os dias FE correspondentes serão liberados automaticamente na escala.`)) return;
  try {
    await api.delete(`/api/funcionarios/${fer.funcionario_id}/ferias/${fer.id}`);
    showToast('Período de férias removido e escala atualizada automaticamente!');
    await Promise.all([carregarFeriasConsolidado(), fetchAuxiliaryData(), fetchData()]);
  } catch (err: any) {
    alert('Erro ao remover férias: ' + (err.response?.data?.detail || err.message));
  }
};

const executarRessincronizacaoFeriasEscalas = async () => {
  sincronizandoFerias.value = true;
  try {
    const res = await gradeService.ressincronizarFeriasEscalas({
      mes: selectedMes.value,
      ano: selectedAno.value,
      uorg_id: selectedUnidadeId.value
    });
    showToast(res.message || 'Férias sincronizadas com as escalas!');
    await Promise.all([carregarFeriasConsolidado(), fetchData()]);
  } catch (err: any) {
    alert('Erro ao sincronizar férias: ' + (err.response?.data?.detail || err.message));
  } finally {
    sincronizandoFerias.value = false;
  }
};

// Importação Controlada em Lote (CSV / Planilha RH)
const importacaoFeriasTexto = ref('');
const importacaoFeriasLoteNome = ref('');
const processandoImportacaoFerias = ref(false);
const resultadoImportacaoFerias = ref<any>(null);

const onArquivoImportacaoFeriasChange = (ev: Event) => {
  const input = ev.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  if (!importacaoFeriasLoteNome.value) {
    importacaoFeriasLoteNome.value = file.name;
  }
  const reader = new FileReader();
  reader.onload = () => {
    importacaoFeriasTexto.value = String(reader.result || '');
  };
  reader.readAsText(file, 'utf-8');
};

const parseTextoImportacaoFerias = (): Array<{ matricula: string; data_inicio: string; data_fim: string; observacao?: string }> => {
  const linhas = importacaoFeriasTexto.value
    .split(/\r?\n/)
    .map(l => l.trim())
    .filter(l => l.length > 0);
  const items: Array<{ matricula: string; data_inicio: string; data_fim: string; observacao?: string }> = [];
  for (const linha of linhas) {
    const lower = linha.toLowerCase();
    if (lower.startsWith('matricula') || lower.startsWith('matrícula') || lower.startsWith('siape')) continue;
    const cols = linha.split(/[;\t,]/).map(c => c.trim());
    if (cols.length >= 3) {
      items.push({
        matricula: cols[0],
        data_inicio: cols[1],
        data_fim: cols[2],
        observacao: cols[3] || undefined
      });
    }
  }
  return items;
};

const executarImportacaoFerias = async (apenasValidar: boolean) => {
  const registros = parseTextoImportacaoFerias();
  if (registros.length === 0) {
    alert('Nenhuma linha válida encontrada. Use o formato: MATRICULA;DATA_INICIO;DATA_FIM;OBSERVACAO');
    return;
  }
  processandoImportacaoFerias.value = true;
  try {
    const res = await gradeService.importarFeriasControlado({
      registros,
      origem_dados: 'IMPORTACAO_PLANILHA',
      lote_importacao: importacaoFeriasLoteNome.value.trim() || undefined,
      apenas_validar: apenasValidar
    });
    resultadoImportacaoFerias.value = res;
    if (!apenasValidar) {
      showToast(`Importação concluída: ${res.inseridos} inserido(s) e ${res.atualizados} atualizado(s) com reflexo automático nas escalas!`);
      await Promise.all([carregarFeriasConsolidado(), fetchAuxiliaryData(), fetchData()]);
    }
  } catch (err: any) {
    alert('Erro na importação controlada de férias: ' + (err.response?.data?.detail || err.message));
  } finally {
    processandoImportacaoFerias.value = false;
  }
};

const fetchAuxiliaryData = async () => {
  try {
    const [unidadesRes, cargosRes, legendasRes, escalasRes, funcRes, feriadosRes, postosRes, scopeRes] = await Promise.all([
      api.get('/api/uorgs'),
      api.get('/api/cargos'),
      api.get('/api/legendas'),
      api.get('/api/escalas'),
      api.get('/api/funcionarios'),
      api.get('/api/feriados'),
      api.get('/api/postos'),
      gerenciaService.getMyScope().catch(() => null)
    ]);
    unidades.value = unidadesRes.data;
    cargos.value = cargosRes.data;
    legendas.value = legendasRes.data;
    escalas.value = escalasRes.data;
    todosFuncionarios.value = funcRes.data;
    feriadosLista.value = feriadosRes.data;
    todosPostos.value = postosRes.data;
    userScope.value = scopeRes;

    // Se for gerente de UORG/posto exclusivo e não tiver unidade selecionada, seleciona a primeira do escopo
    const allowedIds = scopeRes?.uorg_ids || scopeRes?.unidade_ids;
    if (scopeRes && !scopeRes.is_admin && allowedIds && allowedIds.length > 0) {
      if (!selectedUnidadeId.value || !allowedIds.includes(selectedUnidadeId.value)) {
        selectedUnidadeId.value = allowedIds[0];
      }
    }
    // Se for Supervisor de Posto(s) de Serviço, aplica automaticamente o escopo de posto(s)
    const allowedPostos = scopeRes?.posto_ids || [];
    if (scopeRes && !scopeRes.is_admin && scopeRes.nivel === 'POSTO' && allowedPostos.length > 0) {
      if (allowedPostos.length === 1) {
        selectedPostoId.value = allowedPostos[0];
      } else if (selectedPostoId.value && !allowedPostos.includes(selectedPostoId.value)) {
        selectedPostoId.value = undefined;
      }
    }
  } catch (error) {
    console.error('Erro ao carregar dados auxiliares:', error);
  }
};

// Exclusão de escala
const deleteGrade = async (gradeId: number) => {
  if (!confirm('Deseja realmente excluir esta escala mensal?')) return;
  try {
    await gradeService.deleteGrade(gradeId);
    fetchData();
  } catch (err) {
    alert('Erro ao excluir escala.');
  }
};

// ==========================================
// MODAL 1: CRIAR / EDITAR ESCALA
// ==========================================
const showCriarModal = ref(false);
const editingGradeId = ref<number | null>(null);
const editingGradeStatusOriginal = ref<string>('Rascunho');
const isEditingCollaborator = ref(false);
const saving = ref(false);
const modalError = ref('');
const quickFillSigla = ref('');
const modalBodyRef = ref<HTMLElement | null>(null);
const toastMessage = ref('');
const toastType = ref<'success' | 'warning'>('success');
const toastTimeout = ref<any>(null);

const showToast = (msg: string, type: 'success' | 'warning' = 'success') => {
  if (toastTimeout.value) clearTimeout(toastTimeout.value);
  toastType.value = type;
  toastMessage.value = msg;
  toastTimeout.value = setTimeout(() => {
    toastMessage.value = '';
  }, type === 'warning' ? 7500 : 4000);
};

// Helper para formatar hora HH:mm
const formatTime = (timeStr?: string | null) => {
  if (!timeStr) return '';
  return timeStr.substring(0, 5);
};

// ==========================================
// MODAL SELEÇÃO DE DIAS PARA PREENCHIMENTO RÁPIDO
// ==========================================
const showSelecionarDiasModal = ref(false);
const selectedDiasParaPreenchimento = ref<number[]>([]);

const openSelecionarDiasModal = () => {
  if (!quickFillSigla.value) {
    alert('Por favor, selecione primeiro um Código de Escala no combo antes de selecionar os dias.');
    return;
  }
  // Inicializa a seleção com os dias que já possuem essa sigla preenchida (exceto férias bloqueadas)
  const jaPreenchidos = criarDias.value
    .filter(d => !(d.is_ferias || isDiaFeriasColaborador(d.dia)) && d.legenda_sigla && d.legenda_sigla.toUpperCase() === quickFillSigla.value.toUpperCase())
    .map(d => d.dia);
  selectedDiasParaPreenchimento.value = jaPreenchidos.length > 0 ? [...jaPreenchidos] : [];
  showSelecionarDiasModal.value = true;
};

const closeSelecionarDiasModal = () => {
  showSelecionarDiasModal.value = false;
};

const toggleDiaSelecao = (dia: number) => {
  if (isDiaFeriasColaborador(dia)) return;
  const idx = selectedDiasParaPreenchimento.value.indexOf(dia);
  if (idx > -1) {
    selectedDiasParaPreenchimento.value.splice(idx, 1);
  } else {
    selectedDiasParaPreenchimento.value.push(dia);
  }
};

const selectAllDiasModal = () => {
  const todos: number[] = [];
  for (let d = 1; d <= totalDiasMesCriar.value; d++) {
    if (!isDiaFeriasColaborador(d)) {
      todos.push(d);
    }
  }
  selectedDiasParaPreenchimento.value = todos;
};

const selectWeekdaysModal = () => {
  const uteis: number[] = [];
  const feriados = feriadosMesCriarMap.value;
  for (let d = 1; d <= totalDiasMesCriar.value; d++) {
    if (isDiaFeriasColaborador(d)) continue;
    const isWk = isWeekendInMes(d, criarForm.mes, criarForm.ano);
    const isFer = !!feriados[d];
    if (!isWk && !(isFer && respeitarFeriadosDiarista.value)) {
      uteis.push(d);
    }
  }
  selectedDiasParaPreenchimento.value = uteis;
};

const selectWeekendsModal = () => {
  const fds: number[] = [];
  for (let d = 1; d <= totalDiasMesCriar.value; d++) {
    if (isDiaFeriasColaborador(d)) continue;
    if (isWeekendInMes(d, criarForm.mes, criarForm.ano)) {
      fds.push(d);
    }
  }
  selectedDiasParaPreenchimento.value = fds;
};

const clearSelectionModal = () => {
  selectedDiasParaPreenchimento.value = [];
};

const aplicarEscalaDiasSelecionados = () => {
  if (!quickFillSigla.value) {
    alert('Nenhum código de escala selecionado.');
    return;
  }
  if (selectedDiasParaPreenchimento.value.length === 0) {
    alert('Selecione pelo menos um dia para aplicar o código de escala.');
    return;
  }

  const diasSet = new Set(selectedDiasParaPreenchimento.value);
  criarDias.value.forEach(d => {
    if (isDomingoFeriasColaborador(d.dia)) {
      d.legenda_sigla = '';
      d.descricao = undefined;
      d.is_ferias = false;
      return;
    }
    if (d.is_ferias || isDiaFeriasColaborador(d.dia)) {
      d.legenda_sigla = 'FE';
      d.descricao = 'Férias';
      d.is_ferias = true;
      return;
    }
    if (diasSet.has(d.dia)) {
      d.legenda_sigla = quickFillSigla.value;
      d.descricao = undefined;
    }
  });

  showSelecionarDiasModal.value = false;
};

const criarForm = reactive({
  funcionario_id: 0,
  unidade_id: 0,
  posto_id: null as number | null,
  mes: 1,
  ano: 2026,
  status: 'Rascunho',
  carga_horaria_informada: '' as string | number,
  observacao: ''
});

interface CriarDiaItem {
  dia: number;
  legenda_sigla: string;
  descricao?: string;
  is_ferias?: boolean;
}
const criarDias = ref<CriarDiaItem[]>([]);

const STATUS_AVALIACAO_DIVGP = ['Aguardando_DIVGP', 'Em_Analise_DIVGP', 'Aprovada'];
const STATUS_EDITAVEL_POSTO = ['', 'Pendente', 'Sem Escala', 'Rascunho', 'Em_Elaboracao', 'Em elaboração'];

const isRowEmAvaliacaoDivgp = (st?: string | null): boolean => {
  return STATUS_AVALIACAO_DIVGP.includes((st || '').trim());
};

const isStatusEditavelPosto = (st?: string | null): boolean => {
  return STATUS_EDITAVEL_POSTO.includes((st || '').trim());
};

const isRowBloqueadaParaUsuario = (row: ColaboradorGradeRow): boolean => {
  if (row.grade_status === 'Publicada') return true;
  if (isPostoScopedManager.value) {
    return Boolean(row.grade_id) && !isStatusEditavelPosto(row.grade_status);
  }
  if (!authStore.isAdmin && isRowEmAvaliacaoDivgp(row.grade_status)) return true;
  return false;
};

const isGradePublicada = computed(() => {
  return !!editingGradeId.value && editingGradeStatusOriginal.value === 'Publicada';
});

const isGradeBloqueada = computed(() => {
  if (!editingGradeId.value) return false;
  if (editingGradeStatusOriginal.value === 'Publicada') return true;
  if (isPostoScopedManager.value) {
    return !isStatusEditavelPosto(editingGradeStatusOriginal.value);
  }
  if (STATUS_AVALIACAO_DIVGP.includes(editingGradeStatusOriginal.value) && !authStore.isAdmin) return true;
  return false;
});

const totalDiasMesCriar = computed(() => {
  return new Date(criarForm.ano, criarForm.mes, 0).getDate();
});

const funcionariosDisponiveis = computed(() => {
  const unidadeId = Number(criarForm.unidade_id);
  const postoId = criarForm.posto_id ? Number(criarForm.posto_id) : null;

  if (!unidadeId) return todosFuncionarios.value;

  const filtered = todosFuncionarios.value.filter(f => {
    // Se estiver editando esta escala e for o próprio funcionário, sempre inclui
    if ((isEditingCollaborator.value || editingGradeId.value) && f.id === Number(criarForm.funcionario_id)) {
      return true;
    }

    if (!f.lotacoes || f.lotacoes.length === 0) return false;
    return f.lotacoes.some((lot: any) => {
      const lotUorgId = lot.uorg_id || lot.unidade_id;
      if (lotUorgId !== unidadeId) return false;
      // Filtrar por posto se selecionado
      if (postoId && lot.posto_id !== postoId) return false;
      // Apenas lotações ativas (sem data_fim ou data_fim futura)
      if (lot.data_fim) {
        const fim = new Date(lot.data_fim);
        if (fim < new Date()) return false;
      }
      return true;
    });
  });

  // Garantir que se houver um funcionario_id selecionado ele esteja na lista
  if (criarForm.funcionario_id && !filtered.some(f => f.id === Number(criarForm.funcionario_id))) {
    const current = todosFuncionarios.value.find(f => f.id === Number(criarForm.funcionario_id));
    if (current) {
      filtered.unshift(current);
    }
  }

  return [...filtered].sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }));
});

const editingRowFallback = ref<ColaboradorGradeRow | null>(null);

const selectedFuncionarioObj = computed(() => {
  const found = todosFuncionarios.value.find(f => f.id === Number(criarForm.funcionario_id));
  if (found) return found;
  if (editingRowFallback.value && editingRowFallback.value.funcionario_id === Number(criarForm.funcionario_id)) {
    return {
      id: editingRowFallback.value.funcionario_id,
      nome: editingRowFallback.value.nome,
      matricula: editingRowFallback.value.matricula,
      carga_horaria: editingRowFallback.value.carga_horaria_total || 40,
      cargo: { nome: editingRowFallback.value.cargo },
      cargo_id: editingRowFallback.value.cargo_id,
      escala: { sigla: editingRowFallback.value.escala_padrao },
      lotacoes: editingRowFallback.value.lotacoes_info || []
    };
  }
  return null;
});

const formatLotacoesComPostoModal = (lotacoesList: any[]): string => {
  if (!Array.isArray(lotacoesList) || lotacoesList.length === 0) return '';
  const abertas = lotacoesList.filter((l: any) => !l.data_fim || String(l.data_fim).trim() === '');
  const baseList = abertas.length > 0 ? abertas : lotacoesList;
  return baseList
    .map((l: any) => {
      const uorgId = l.uorg_id || l.unidade_id;
      const uorgNome =
        l.uorg?.nome ||
        l.unidade?.nome ||
        l.unidade_nome ||
        unidades.value.find(u => u.id === Number(uorgId))?.nome ||
        'Unidade';
      const postoId = l.posto_id || l.posto?.id;
      const postoNome =
        l.posto?.nome ||
        l.posto_nome ||
        (postoId ? todosPostos.value.find(p => p.id === Number(postoId))?.nome : null);
      if (postoNome) {
        return `${uorgNome} (Posto: ${postoNome})`;
      }
      return uorgNome;
    })
    .join(' e ');
};

const getPostoNomeModalAtual = (): string => {
  if (criarForm.posto_id) {
    const found = todosPostos.value.find(p => p.id === Number(criarForm.posto_id));
    if (found?.nome) return found.nome;
  }
  if (editingRowFallback.value?.posto_nome && editingRowFallback.value.posto_nome !== 'Geral') {
    return editingRowFallback.value.posto_nome;
  }
  if (selectedFuncionarioObj.value?.lotacoes) {
    const lotDaUnidade = selectedFuncionarioObj.value.lotacoes.find(
      (l: any) => (l.uorg_id || l.unidade_id) === Number(criarForm.unidade_id) && (!l.data_fim || String(l.data_fim).trim() === '')
    );
    const pNome =
      lotDaUnidade?.posto?.nome ||
      lotDaUnidade?.posto_nome ||
      (lotDaUnidade?.posto_id ? todosPostos.value.find(p => p.id === Number(lotDaUnidade.posto_id))?.nome : null);
    if (pNome) return pNome;
  }
  return 'Geral (Todos)';
};

const getOutrasAlocacoesDiaModal = (diaNum: number): Array<any> => {
  const funcId = Number(criarForm.funcionario_id);
  if (!funcId) return [];
  const row =
    (editingRowFallback.value && Number(editingRowFallback.value.funcionario_id) === funcId)
      ? editingRowFallback.value
      : matrixData.value.find(r => Number(r.funcionario_id) === funcId);
  if (!row || !Array.isArray(row.dias)) return [];
  const diaItem = row.dias.find(d => Number(d.dia) === Number(diaNum));
  if (!diaItem || !Array.isArray(diaItem.outras_alocacoes)) return [];
  return diaItem.outras_alocacoes;
};

const postosVinculadosAoColaboradorModal = computed(() => {
  const f = selectedFuncionarioObj.value;
  if (!f || !Array.isArray(f.lotacoes)) return [];
  const abertas = f.lotacoes.filter((l: any) => !l.data_fim || String(l.data_fim).trim() === '');
  const base = abertas.length > 0 ? abertas : f.lotacoes;
  const seen = new Set<number>();
  const lista: Array<{ id: number; nome: string; uorg_id: number; unidade_nome: string }> = [];
  const allowedPostosSet = isPostoScopedManager.value ? new Set<number>(userScope.value?.posto_ids || []) : null;
  for (const l of base) {
    const pid = Number(l.posto_id || l.posto?.id || 0);
    if (!pid || seen.has(pid)) continue;
    if (allowedPostosSet && !allowedPostosSet.has(pid)) continue;
    seen.add(pid);
    const uid = Number(l.uorg_id || l.unidade_id || criarForm.unidade_id || 0);
    const pNome =
      l.posto?.nome ||
      l.posto_nome ||
      todosPostos.value.find(p => Number(p.id) === pid)?.nome ||
      `Posto #${pid}`;
    const uNome =
      l.uorg?.nome ||
      l.unidade?.nome ||
      l.unidade_nome ||
      unidades.value.find(u => Number(u.id) === uid)?.nome ||
      '';
    lista.push({ id: pid, nome: pNome, uorg_id: uid, unidade_nome: uNome });
  }
  return lista;
});

const loadingPostoModal = ref(false);

const carregarGradeDoPostoNoModal = async (funcionarioId: number, unidadeId: number, postoId: number | null) => {
  loadingPostoModal.value = true;
  try {
    const resMatrix = await gradeService.getMatrix({
      mes: Number(criarForm.mes),
      ano: Number(criarForm.ano),
      unidade_id: unidadeId,
      posto_id: postoId || undefined,
      incluir_subordinadas: false
    });
    const rowPosto = resMatrix.find(r => Number(r.funcionario_id) === Number(funcionarioId));
    if (rowPosto) {
      editingRowFallback.value = rowPosto;
      const gradePertenceAoPosto =
        rowPosto.grade_id &&
        (!postoId || !rowPosto.posto_id || Number(rowPosto.posto_id) === Number(postoId));
      editingGradeId.value = gradePertenceAoPosto ? rowPosto.grade_id : null;
      const stPosto = gradePertenceAoPosto ? (rowPosto.grade_status || 'Rascunho') : 'Rascunho';
      editingGradeStatusOriginal.value = stPosto;
      criarForm.status = stPosto;
      const chSalvaPosto =
        gradePertenceAoPosto && rowPosto.carga_horaria_informada !== null && rowPosto.carga_horaria_informada !== undefined && Number(rowPosto.carga_horaria_informada) > 0
          ? Number(rowPosto.carga_horaria_informada)
          : null;
      criarForm.carga_horaria_informada = chSalvaPosto !== null ? String(chSalvaPosto) : '';
      criarForm.observacao = gradePertenceAoPosto ? (rowPosto.observacao || '') : '';

      const numDias = totalDiasMesCriar.value;
      const diasList: CriarDiaItem[] = [];
      for (let d = 1; d <= numDias; d++) {
        const existingDia = rowPosto.dias.find(item => Number(item.dia) === d);
        const emFerias = Boolean(isDiaFeriasColaborador(d));
        const sigExist = gradePertenceAoPosto ? (existingDia?.sigla || '').trim().toUpperCase() : '';
        const isSigFeriasOrf = !emFerias && (sigExist === 'FE' || sigExist === 'FERIAS' || sigExist === 'FÉRIAS');
        const isAbonoSig = sigExist === 'AB' || sigExist.startsWith('AB');
        const siglaBruta = emFerias
          ? 'FE'
          : (isSigFeriasOrf ? '' : (isAbonoSig ? 'ABONO' : (gradePertenceAoPosto ? (existingDia?.sigla || '') : '')));
        const siglaResolved = normalizarSiglaParaSelectModal(siglaBruta);
        diasList.push({
          dia: d,
          legenda_sigla: siglaResolved,
          descricao: emFerias ? 'Férias' : (isSigFeriasOrf ? undefined : (isAbonoSig ? 'Abono' : (gradePertenceAoPosto ? (existingDia?.descricao || undefined) : undefined))),
          is_ferias: emFerias
        });
      }
      criarDias.value = diasList;
    } else {
      editingGradeId.value = null;
      editingGradeStatusOriginal.value = 'Rascunho';
      criarForm.status = 'Rascunho';
      criarForm.carga_horaria_informada = '';
      criarForm.observacao = '';
      setupCriarDias();
    }
  } catch (err) {
    console.warn('Erro ao carregar grade específica do posto:', err);
  } finally {
    loadingPostoModal.value = false;
  }
};

const onModalPostoEditChange = async () => {
  if (!criarForm.funcionario_id) return;
  const targetPosto = postosVinculadosAoColaboradorModal.value.find(p => Number(p.id) === Number(criarForm.posto_id));
  if (targetPosto && targetPosto.uorg_id) {
    criarForm.unidade_id = targetPosto.uorg_id;
  }
  await carregarGradeDoPostoNoModal(
    Number(criarForm.funcionario_id),
    Number(criarForm.unidade_id),
    criarForm.posto_id ? Number(criarForm.posto_id) : null
  );
};

const TURNOS_DIARISTA_MAP: Record<string, number> = {
  M8: 4, M10: 4, M26: 4, T10: 4, T11: 4, T25: 4, T26: 4, T27: 4, N11: 4,
  M1: 4, M2: 4, M3: 4, M4: 4, M5: 4, M19: 4,
  T1: 4, T2: 4, T3: 4, T4: 4, T5: 4, T9: 4,
  '4H': 4, AFIN4: 4, FE4: 4,
  P5H7I: 5, '5H': 5, FE5: 5, M13: 5, M18: 5, T14: 5,
  M: 6, M6: 6, MANHA: 6, 'MANHÃ': 6, M9: 6, M11: 6, M12: 6, M14: 6, M15: 6, M17: 6, M20: 6,
  T: 6, T6: 6, TARDE: 6, T7: 6, T12: 6, T13: 6, T15: 6, T16: 6, T17: 6, T18: 6, T19: 6, T20: 6, T28: 6,
  TN2: 6, TN3: 6, TN4: 6, MT9: 6, MT10: 6,
  '6H': 6, AFIN6: 6, FD6: 6, FD: 6, FE6: 6,
  AFIN7: 7, '7H': 7, FE7: 7,
  MT: 8, D8: 8, ADM: 8, '8H': 8, P8H13I: 8, P8H14I: 8, PM8H7: 8, PM8H8: 8,
  MT1: 8, MT2: 8, MT3: 8, MT4: 8, MT5: 8, MT6: 8, MT7: 8, MT8: 8, MT11: 8, MT12: 8, MT13: 8,
  MT14: 8, MT15: 8, MT16: 8, MT17: 8, MT18: 8, MT19: 8, MT20: 8, MT21: 8, MT22: 8, MT23: 8,
  MT24: 8, MT25: 8, MT26: 8, MT27: 8, MT28: 8, MT29: 8, MT30: 8, MT31: 8, MT32: 8, MT33: 8,
  MT34: 8, MT35: 8, MT36: 8, MT37: 8, MT38: 8, MT39: 8, MT40: 8, MT41: 8, MT42: 8, MT43: 8,
  MT44: 8, MT45: 8, MT46: 8, MT47: 8, MT48: 8, MT49: 8,
  AFIN8: 8, FD8: 8, FE8: 8
};

const TURNOS_PLANTONISTA_MAP: Record<string, number> = {
  PM10H7: 10, PM10H8: 10, '10H': 10, FE10: 10,
  D: 12, SD: 12, DIA: 12, DIURNO: 12, P12D: 12, '12X36': 12, P12: 12, DA12: 12, M7: 12,
  D1: 12, D2: 12, D3: 12, D4: 12, D5: 12, D6: 12, D7: 12, D9: 12,
  // Plantões noturnos que cobrem 22h–05h (+1h noturna: 12h -> 13h)
  N: 13, SN: 13, NOITE: 13, NOTURNO: 13, P12N: 13, '12H': 12,
  N1: 13, N2: 13, N3: 13, N4: 13, N5: 13, N6: 13, N7: 13, N8: 13, N9: 13,
  FE12: 12, FE12D: 12, FE12N: 13,
  M16: 16, PMHD16: 16, '16H': 16, FE16: 16, DA16: 16,
  PM18H7: 18, PM18H8: 18, '18H': 18, FE18: 18, DA18: 18,
  PM20H7: 20, PM20H8: 20, '20H': 20, FE20: 20,
  // Plantões 24h diurno+noturno (DN* cobrem 22h–05h: 24h -> 25h)
  PM1: 24, P24: 24, '24H': 24, FE24: 24, DN: 25, DN1: 25, DN2: 25, DN3: 25, DN4: 25, DN5: 25, DN6: 25,
  SOB: 12, SOB12: 12, SOB24: 24
};

const isVinculoRjuModal = (vinculoNome?: string | null): boolean => {
  return (vinculoNome || '').trim().toUpperCase().includes('RJU');
};

const obterRegimeRegraModal = (chSemanal: number, vinculoNome?: string | null): 'ASSISTENCIAL_24H' | 'RJU_6H_SEG_SEX' | 'EBSERH_6H_SEG_SAB' | null => {
  if (chSemanal === 24) return 'ASSISTENCIAL_24H';
  if (isVinculoRjuModal(vinculoNome)) {
    if (chSemanal === 30 || chSemanal === 36) return 'RJU_6H_SEG_SEX';
  } else {
    if (chSemanal === 36) return 'EBSERH_6H_SEG_SAB';
  }
  return null;
};

const obterHorasDiaristaModal = (siglas: Array<string | null | undefined>, chSemanal: number, escalaPadrao?: any): number => {
  if (chSemanal === 24) return 0;

  const turnosDiaristas: number[] = [];
  let qtdPlantonista = 0;
  let temFeriadoOuFerias = false;
  const auxDiarista = new Set(['FD', 'FD0', 'FD6', 'FD8', 'FE4', 'FE5', 'FE6', 'FE7', 'FE8']);

  for (const raw of siglas) {
    if (!raw) continue;
    const s = raw.trim().toUpperCase();
    if (s in TURNOS_PLANTONISTA_MAP) {
      qtdPlantonista++;
    } else if (s in TURNOS_DIARISTA_MAP && !auxDiarista.has(s)) {
      turnosDiaristas.push(TURNOS_DIARISTA_MAP[s]);
    } else if (['FR', 'FD', 'FD0', 'FD6', 'FD8', 'FER', 'FERIADO', 'FE', 'FERIAS', 'FÉRIAS'].includes(s) || auxDiarista.has(s)) {
      temFeriadoOuFerias = true;
    }
  }

  if (qtdPlantonista > 0 && (qtdPlantonista >= turnosDiaristas.length || chSemanal === 24)) {
    return 0;
  }

  if (turnosDiaristas.length > 0) {
    const freq: Record<number, number> = {};
    for (const h of turnosDiaristas) {
      freq[h] = (freq[h] || 0) + 1;
    }
    return Number(Object.keys(freq).sort((a, b) => freq[Number(b)] - freq[Number(a)])[0]);
  }

  if (escalaPadrao) {
    const escSigla = (escalaPadrao.sigla || '').trim().toUpperCase();
    const escCodigo = (escalaPadrao.codigo || '').trim().toUpperCase();
    if (escSigla in TURNOS_DIARISTA_MAP) return TURNOS_DIARISTA_MAP[escSigla];
    if (
      ['DIARISTA', '5X2', 'ADM', 'SEG-SEX', '40H', '30H', '20H'].some(t => escSigla.includes(t)) ||
      escCodigo.includes('DIARISTA')
    ) {
      if (chSemanal === 30 || chSemanal === 24) return 6;
      if (chSemanal === 20) return 4;
      if (chSemanal === 40) return 8;
      return Math.round((chSemanal / 5) * 10) / 10;
    }
  }

  if (temFeriadoOuFerias && qtdPlantonista === 0) {
    if (chSemanal >= 40) return 8;
    if (chSemanal === 24) return 4.8;
    if (chSemanal <= 20) return 4;
    return 6;
  }
  return 0;
};

const obterHorasAbonoModal = (
  siglas: Array<string | null | undefined>,
  chSemanal: number,
  horasDiarista: number,
  escalaPadrao?: any
): number => {
  if (horasDiarista > 0) return horasDiarista;

  const freqPlantao: Record<number, number> = {};
  const freqDiarista: Record<number, number> = {};
  const auxDiarista = new Set(['FD', 'FD0', 'FD6', 'FD8', 'FE4', 'FE5', 'FE6', 'FE7', 'FE8']);
  for (const raw of siglas) {
    if (!raw) continue;
    const s = raw.trim().toUpperCase();
    if (s in TURNOS_PLANTONISTA_MAP) {
      const h = TURNOS_PLANTONISTA_MAP[s];
      freqPlantao[h] = (freqPlantao[h] || 0) + 1;
    } else if (s in TURNOS_DIARISTA_MAP && !auxDiarista.has(s)) {
      const h = TURNOS_DIARISTA_MAP[s];
      freqDiarista[h] = (freqDiarista[h] || 0) + 1;
    }
  }
  const keys = Object.keys(freqPlantao);
  if (keys.length > 0) {
    return Number(keys.sort((a, b) => freqPlantao[Number(b)] - freqPlantao[Number(a)])[0]);
  }
  const keysDiarista = Object.keys(freqDiarista);
  if (keysDiarista.length > 0) {
    return Number(keysDiarista.sort((a, b) => freqDiarista[Number(b)] - freqDiarista[Number(a)])[0]);
  }

  if (escalaPadrao) {
    const escSigla = (escalaPadrao.sigla || '').trim().toUpperCase();
    if (escSigla in TURNOS_PLANTONISTA_MAP) return TURNOS_PLANTONISTA_MAP[escSigla];
    if (escSigla in TURNOS_DIARISTA_MAP) return TURNOS_DIARISTA_MAP[escSigla];
  }

  if (chSemanal >= 40) return 8;
  if (chSemanal <= 20) return 4;
  return 6;
};

const calcularHorasSigla = (
  sigla?: string | null,
  horasDiarista: number = 0,
  horasFeriasDia: number = 0,
  isDiaUtilSemana: boolean = true,
  horasAbonoDia: number = 0
): number => {
  if (!sigla) return 0;
  const s = sigla.trim().toUpperCase();

  // Código único ABONO (sem faixa fixa de horas): contabiliza a carga horária correspondente ao dia do colaborador
  if (s === 'ABONO' || s === 'AB' || s.startsWith('AB')) {
    if (horasAbonoDia > 0) return horasAbonoDia;
    if (horasDiarista > 0) return horasDiarista;
    return 0;
  }

  // Folga diarista compensada com carga explícita
  if (s === 'FD6') {
    return isDiaUtilSemana ? (horasDiarista > 0 ? horasDiarista : 6) : 0;
  }
  if (s === 'FD8') {
    return isDiaUtilSemana ? (horasDiarista > 0 ? horasDiarista : 8) : 0;
  }

  // Marcação de feriado (FR, FD, FD0, FER, FERIADO):
  // Feriado sem turno efetivo contabiliza 0h para todos os colaboradores (a CH mensal informada já desconta feriados).
  if (['FR', 'FD', 'FD0', 'FER', 'FERIADO'].includes(s)) {
    return 0;
  }

  // Férias genéricas (FE): contabiliza horasFeriasDia (já filtrado por dias computáveis pelo chamador)
  if (['FE', 'FERIAS', 'FÉRIAS'].includes(s)) {
    return horasFeriasDia > 0 ? horasFeriasDia : 0;
  }

  // Códigos de Compensação de Horas (CH6, CH12, CH12D, CH12N, CH4, CH8, CH, AC, etc.)
  // Todos entram no cálculo da carga horária na grade; turnos noturnos (ex: CH12N) somam +1h (12h -> 13h).
  const matchCh = s.match(/^CH(\d+(?:\.\d+)?)([DN])?$/);
  if (matchCh) {
    let horasCh = parseFloat(matchCh[1]);
    if (matchCh[2] === 'N') {
      horasCh += 1;
    }
    return Math.round(horasCh * 10) / 10;
  }
  if (s === 'CH' || s === 'AC') {
    if (horasAbonoDia > 0) return horasAbonoDia;
    if (horasDiarista > 0) return horasDiarista;
    return 0;
  }

  // Mapeamentos padronizados (inclui FE6, FE8, FE12, FE12D, D6, N8, MT16, etc.)
  if (s in TURNOS_DIARISTA_MAP) return TURNOS_DIARISTA_MAP[s];
  if (s in TURNOS_PLANTONISTA_MAP) return TURNOS_PLANTONISTA_MAP[s];

  if (
    ['F', 'FOLGA', 'RC', 'RECESSO', 'LM', 'LP', 'A', 'FJ', 'LIC', 'LMS', 'LMT', 'AF', 'AFASTAMENTO'].includes(s)
  ) {
    return 0;
  }

  // Verificar se há escala cadastrada com essa sigla ou código
  const escalaObj = escalas.value.find(e => e.sigla?.toUpperCase() === s || e.codigo?.toUpperCase() === s);
  if (escalaObj && escalaObj.inicio_jornada && escalaObj.fim_jornada) {
    const [hIni, mIni] = escalaObj.inicio_jornada.split(':').map(Number);
    const [hFim, mFim] = escalaObj.fim_jornada.split(':').map(Number);
    const minIni = hIni * 60 + (mIni || 0);
    const minFim = hFim * 60 + (mFim || 0);
    if (minFim > minIni) {
      return Math.round((minFim - minIni) / 60);
    } else if (minFim < minIni) {
      let hNot = (24 * 60 - minIni + minFim) / 60;
      if (minIni <= 22 * 60 && minFim >= 5 * 60) {
        hNot += 1;
      }
      return Math.round(hNot);
    } else {
      return 0;
    }
  }

  return 6;
};

const computedHorasCriarModal = computed(() => {
  const f = selectedFuncionarioObj.value;
  const chSemanal = f?.carga_horaria || f?.cargo?.carga_horaria || 40;
  const vinculoNome = f?.vinculo?.nome || editingRowFallback.value?.vinculo || '';
  const regimeRegra = obterRegimeRegraModal(chSemanal, vinculoNome);
  const mes = Number(criarForm.mes);
  const ano = Number(criarForm.ano);
  const totalDias = new Date(ano, mes, 0).getDate();

  const siglasOutrosPostos: string[] = [];
  for (let dNum = 1; dNum <= totalDias; dNum++) {
    for (const oa of getOutrasAlocacoesDiaModal(dNum)) {
      if (oa?.sigla) siglasOutrosPostos.push(oa.sigla);
    }
  }
  const siglasModal = [...criarDias.value.map(d => d.legenda_sigla), ...siglasOutrosPostos];
  let horasDiarista = regimeRegra !== null ? 0 : obterHorasDiaristaModal(siglasModal, chSemanal, f?.escala);

  const escalaSigla = f?.escala?.sigla?.toUpperCase() || '';
  const escalaCodigo = f?.escala?.codigo?.toUpperCase() || '';
  const temPlantaoModal = siglasModal.some(raw => raw && raw.trim().toUpperCase() in TURNOS_PLANTONISTA_MAP);

  const isDiarista = regimeRegra !== null ? false : (
    horasDiarista > 0 ||
    (!temPlantaoModal && (
      (f?.escala && !f?.escala?.apenas_assistenciais) ||
      ['DIARISTA', '5X2', 'ADM', 'SEG-SEX', '40H', '30H', '20H'].some(term => escalaSigla.includes(term)) ||
      escalaCodigo.includes('DIARISTA')
    ))
  );
  if (isDiarista && horasDiarista === 0) {
    horasDiarista = Math.round((chSemanal / 5) * 10) / 10;
  }

  const feriados = feriadosMesCriarMap.value;
  const feriadosOficiais = feriadosOficiaisMesCriarSet.value;
  let horasEscaladas = 0;
  const horasPorDia: Record<number, number> = {};
  const temAlgumDiaPreenchido = siglasModal.some(raw => raw && raw.trim() !== '');
  const horasFeriasPadrao = regimeRegra === 'ASSISTENCIAL_24H'
    ? 4
    : (regimeRegra === 'EBSERH_6H_SEG_SAB' || regimeRegra === 'RJU_6H_SEG_SEX'
        ? 6
        : (horasDiarista > 0 ? horasDiarista : Math.round((chSemanal / 5) * 10) / 10));
  const horasAbonoPadrao = obterHorasAbonoModal(siglasModal, chSemanal, horasDiarista, f?.escala);

  let horasPostoAtual = 0;
  let horasOutrosPostos = 0;
  criarDias.value.forEach(d => {
    const diaNum = Number(d.dia);
    const dayOfWeek = new Date(ano, mes - 1, diaNum).getDay(); // 0=Dom, 1=Seg .. 6=Sáb
    const isDomingo = dayOfWeek === 0;
    const isWk = dayOfWeek === 0 || dayOfWeek === 6;
    const isFerOficial = feriadosOficiais.has(diaNum);
    const isDiaUtilSemana = !isWk;
    let horasFeriasDia = 0;
    if (regimeRegra === 'ASSISTENCIAL_24H') {
      horasFeriasDia = (!isDomingo && !isFerOficial) ? 4 : 0;
    } else if (regimeRegra === 'EBSERH_6H_SEG_SAB') {
      horasFeriasDia = (!isDomingo && !isFerOficial) ? 6 : 0;
    } else if (regimeRegra === 'RJU_6H_SEG_SEX') {
      horasFeriasDia = (!isWk && !isFerOficial) ? 6 : 0;
    } else {
      horasFeriasDia = isDiaUtilSemana ? horasFeriasPadrao : 0;
    }
    const siglaAtualUpper = (d.legenda_sigla || '').trim().toUpperCase();
    const isDiaFeriasAtual = ['FE', 'FERIAS', 'FÉRIAS'].includes(siglaAtualUpper);
    const outrasNoDia = getOutrasAlocacoesDiaModal(diaNum);
    let hOutrasDia = 0;
    if (!isDiaFeriasAtual) {
      for (const oa of outrasNoDia) {
        const oaSigUpper = (oa?.sigla || '').trim().toUpperCase();
        if (oa?.sigla && !['FE', 'FERIAS', 'FÉRIAS'].includes(oaSigUpper)) {
          hOutrasDia += calcularHorasSigla(oa.sigla, horasDiarista, horasFeriasDia, isDiaUtilSemana, horasAbonoPadrao);
        }
      }
    }
    horasOutrosPostos += hOutrasDia;

    const siglaEfetiva = (d.legenda_sigla && d.legenda_sigla.trim() !== '')
      ? d.legenda_sigla
      : (hOutrasDia === 0 && isDiarista && isFerOficial && isDiaUtilSemana && temAlgumDiaPreenchido ? 'FR' : '');
    const h = calcularHorasSigla(siglaEfetiva, horasDiarista, horasFeriasDia, isDiaUtilSemana, horasAbonoPadrao);
    horasPostoAtual += h;
    horasEscaladas += (h + hOutrasDia);
    horasPorDia[diaNum] = h + hOutrasDia;
  });
  horasPostoAtual = Math.round(horasPostoAtual * 10) / 10;
  horasOutrosPostos = Math.round(horasOutrosPostos * 10) / 10;
  horasEscaladas = Math.round(horasEscaladas * 10) / 10;

  let diasUteis = 0;
  let diasSegSabSemFer = 0;
  let diasSegSexSemFer = 0;
  for (let d = 1; d <= totalDias; d++) {
    const dayOfWeek = new Date(ano, mes - 1, d).getDay();
    const isDomingo = dayOfWeek === 0;
    const isWk = dayOfWeek === 0 || dayOfWeek === 6;
    const isFer = !!feriados[d];
    const isFerOficial = feriadosOficiais.has(d);
    const trabalhouNoFeriado = (horasPorDia[d] || 0) > 0;
    if (!isDomingo && !isFerOficial) {
      diasSegSabSemFer++;
    }
    if (!isWk && !isFerOficial) {
      diasSegSexSemFer++;
    }
    if (!isWk && (isDiarista || !isFer || trabalhouNoFeriado)) {
      diasUteis++;
    }
  }

  let cargaSugeridaRegra = 0;
  let cargaSugeridaDescricao = '';
  if (f) {
    if (regimeRegra === 'ASSISTENCIAL_24H') {
      cargaSugeridaRegra = Math.round(diasSegSabSemFer * 4.0 * 10) / 10;
      cargaSugeridaDescricao = `Regra 24h (${diasSegSabSemFer}d seg–sáb sem dom/feriados × 4h = ${cargaSugeridaRegra}h)`;
    } else if (regimeRegra === 'EBSERH_6H_SEG_SAB') {
      cargaSugeridaRegra = Math.round(diasSegSabSemFer * 6.0 * 10) / 10;
      cargaSugeridaDescricao = `Regra EBSERH 36h (${diasSegSabSemFer}d seg–sáb sem dom/feriados × 6h = ${cargaSugeridaRegra}h)`;
    } else if (regimeRegra === 'RJU_6H_SEG_SEX') {
      cargaSugeridaRegra = Math.round(diasSegSexSemFer * 6.0 * 10) / 10;
      cargaSugeridaDescricao = `Regra RJU 6h (${diasSegSexSemFer}d seg–sex sem sáb/dom/feriados × 6h = ${cargaSugeridaRegra}h)`;
    } else if (isDiarista) {
      cargaSugeridaRegra = Math.round(diasUteis * (chSemanal / 5.0) * 10) / 10;
      cargaSugeridaDescricao = `Regra Diarista ${chSemanal}h (${diasUteis}d úteis × ${Math.round((chSemanal / 5.0) * 10) / 10}h = ${cargaSugeridaRegra}h)`;
    } else {
      cargaSugeridaRegra = Math.round(((chSemanal * totalDias) / 7.0) * 10) / 10;
      cargaSugeridaDescricao = `Regra ${chSemanal}h/sem (${cargaSugeridaRegra}h no mês)`;
    }
  }

  const chInfRaw = String(criarForm.carga_horaria_informada ?? '').replace(',', '.').trim();
  const chInfParsed = Number(chInfRaw);
  const usandoCargaInformada = Boolean(chInfRaw && !Number.isNaN(chInfParsed) && chInfParsed > 0);
  const tetoMensal = usandoCargaInformada ? Math.round(chInfParsed * 10) / 10 : 0;

  const ultrapassou = usandoCargaInformada && horasEscaladas > tetoMensal;
  const horasExcedentes = usandoCargaInformada ? Math.max(0, Math.round((horasEscaladas - tetoMensal) * 10) / 10) : 0;
  const saldoRestante = usandoCargaInformada ? Math.max(0, Math.round((tetoMensal - horasEscaladas) * 10) / 10) : 0;
  const porcentagemAlocada = (usandoCargaInformada && tetoMensal > 0) ? Math.min(100, Math.round((horasEscaladas / tetoMensal) * 100)) : 0;

  return {
    chSemanal,
    tetoMensal,
    usandoCargaInformada,
    cargaSugeridaRegra,
    cargaSugeridaDescricao,
    horasEscaladas,
    horasPostoAtual,
    horasOutrosPostos,
    ultrapassou,
    horasExcedentes,
    saldoRestante,
    porcentagemAlocada,
    isDiarista
  };
});

const formatDateBR = (isoStr?: string | null): string => {
  if (!isoStr) return '';
  const clean = String(isoStr).substring(0, 10);
  const parts = clean.split('-');
  if (parts.length !== 3) return clean;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
};

const periodosFeriasMesCriar = computed(() => {
  const funcId = Number(criarForm.funcionario_id);
  if (!funcId) return [];
  const fObj = todosFuncionarios.value.find(f => Number(f.id) === funcId) || selectedFuncionarioObj.value;
  if (!fObj || !Array.isArray((fObj as any).ferias)) return [];

  const mesStr = String(criarForm.mes).padStart(2, '0');
  const lastDay = String(totalDiasMesCriar.value).padStart(2, '0');
  const startMonth = `${criarForm.ano}-${mesStr}-01`;
  const endMonth = `${criarForm.ano}-${mesStr}-${lastDay}`;

  return (fObj as any).ferias.filter((feria: any) => {
    const ini = String(feria.data_inicio || '').substring(0, 10);
    const fim = String(feria.data_fim || '').substring(0, 10);
    return ini && fim && ini <= endMonth && fim >= startMonth;
  });
});

const isDiaNoPeriodoFeriasBruto = (dia: number): boolean => {
  const funcId = Number(criarForm.funcionario_id);
  if (!funcId) return false;

  // 1. Verificar períodos de férias cadastrados no objeto do funcionário (data_inicio <= data <= data_fim)
  const fObj = todosFuncionarios.value.find(f => Number(f.id) === funcId) || selectedFuncionarioObj.value;
  if (fObj && Array.isArray((fObj as any).ferias) && (fObj as any).ferias.length > 0) {
    const mesStr = String(criarForm.mes).padStart(2, '0');
    const diaStr = String(dia).padStart(2, '0');
    const dataAlvo = `${criarForm.ano}-${mesStr}-${diaStr}`;
    const emFerias = (fObj as any).ferias.some((feria: any) => {
      const ini = String(feria.data_inicio || '').substring(0, 10);
      const fim = String(feria.data_fim || '').substring(0, 10);
      return ini && fim && dataAlvo >= ini && dataAlvo <= fim;
    });
    if (emFerias) return true;
  }

  // 2. Fallback: verificar na linha da matriz (row.dias) se o mês/ano corresponder ao da matriz carregada
  if (Number(criarForm.mes) === Number(selectedMes.value) && Number(criarForm.ano) === Number(selectedAno.value)) {
    const row = (editingRowFallback.value && Number(editingRowFallback.value.funcionario_id) === funcId)
      ? editingRowFallback.value
      : matrixData.value.find(r => Number(r.funcionario_id) === funcId);
    const diaRow = row?.dias?.find(d => Number(d.dia) === Number(dia));
    if (diaRow?.is_ferias) return true;
  }

  return false;
};

const isDomingoNoMesCriar = (dia: number): boolean => {
  return new Date(Number(criarForm.ano), Number(criarForm.mes) - 1, dia).getDay() === 0;
};

const isDomingoFeriasColaborador = (dia: number): boolean => {
  return isDomingoNoMesCriar(dia) && isDiaNoPeriodoFeriasBruto(dia);
};

// Retorna true apenas nos dias de férias que recebem marcação 'FE' (não marca 'FE' no domingo)
const isDiaFeriasColaborador = (dia: number): boolean => {
  if (isDomingoNoMesCriar(dia)) return false;
  return isDiaNoPeriodoFeriasBruto(dia);
};

const aplicarFeriasNosDiasCriar = () => {
  criarDias.value.forEach(d => {
    const emFerias = isDiaFeriasColaborador(d.dia);
    if (emFerias) {
      d.legenda_sigla = 'FE';
      d.descricao = 'Férias';
      d.is_ferias = true;
    } else if (d.is_ferias) {
      d.legenda_sigla = '';
      d.descricao = undefined;
      d.is_ferias = false;
    }
  });
};

const onCriarUnidadeChange = () => {
  // Ao mudar a unidade, reseta o posto e colaborador (o filtro vai atualizar)
  criarForm.posto_id = null;
  criarForm.funcionario_id = 0;
  setupCriarDias();
};

const onCriarPostoChange = async () => {
  // Ao selecionar um posto, preencher a unidade automaticamente
  if (criarForm.posto_id) {
    const posto = todosPostos.value.find(p => p.id === Number(criarForm.posto_id));
    if (posto && posto.uorg_id && posto.uorg_id !== criarForm.unidade_id) {
      criarForm.unidade_id = posto.uorg_id;
    }
  }
  // Se já houver um colaborador selecionado e ele pertencer a este posto, carrega a grade deste posto sem limpar o colaborador
  if (criarForm.funcionario_id) {
    const pertence = funcionariosDisponiveis.value.some(f => Number(f.id) === Number(criarForm.funcionario_id));
    if (pertence) {
      await carregarGradeDoPostoNoModal(
        Number(criarForm.funcionario_id),
        Number(criarForm.unidade_id),
        criarForm.posto_id ? Number(criarForm.posto_id) : null
      );
      return;
    }
  }
  criarForm.funcionario_id = 0;
  setupCriarDias();
};

const onFuncionarioChange = async () => {
  // Ao selecionar um colaborador no modo criação, preenche automaticamente os dias de férias com 'FE' e os bloqueia,
  // e carrega a grade do Posto de Serviço selecionado (se já existir) sem sobrescrever outros postos
  setupCriarDias();
  if (criarForm.funcionario_id) {
    try {
      const resFunc = await api.get(`/api/funcionarios/${criarForm.funcionario_id}`);
      if (resFunc.data) {
        const idx = todosFuncionarios.value.findIndex(f => f.id === Number(criarForm.funcionario_id));
        if (idx > -1) {
          todosFuncionarios.value[idx] = resFunc.data;
        } else {
          todosFuncionarios.value.push(resFunc.data);
        }
        if (!criarForm.posto_id && Array.isArray(resFunc.data.lotacoes)) {
          const lotUnid = resFunc.data.lotacoes.find(
            (l: any) =>
              (Number(l.uorg_id || l.unidade_id) === Number(criarForm.unidade_id)) &&
              l.posto_id &&
              (!l.data_fim || String(l.data_fim).trim() === '')
          );
          if (lotUnid?.posto_id) {
            criarForm.posto_id = Number(lotUnid.posto_id);
          }
        }
      }
    } catch (e) {
      console.warn('Não foi possível atualizar férias do funcionário:', e);
    }
    await carregarGradeDoPostoNoModal(
      Number(criarForm.funcionario_id),
      Number(criarForm.unidade_id),
      criarForm.posto_id ? Number(criarForm.posto_id) : null
    );
    aplicarFeriasNosDiasCriar();
  }
};

const openCriarModal = () => {
  modalError.value = '';
  isEditingCollaborator.value = false;
  editingGradeId.value = null;
  editingGradeStatusOriginal.value = 'Rascunho';
  editingRowFallback.value = null;
  criarForm.funcionario_id = 0;
  criarForm.unidade_id = selectedUnidadeId.value || (unidadesDisponiveis.value[0]?.id || unidades.value[0]?.id || 1);
  criarForm.posto_id = selectedPostoId.value
    ? Number(selectedPostoId.value)
    : (isPostoScopedManager.value && userScope.value?.posto_ids?.length ? Number(userScope.value.posto_ids[0]) : null);
  criarForm.mes = selectedMes.value;
  criarForm.ano = selectedAno.value;
  criarForm.status = 'Rascunho';
  criarForm.carga_horaria_informada = '';
  criarForm.observacao = '';

  setupCriarDias();
  showCriarModal.value = true;
};

const openEditarGrade = async (row: ColaboradorGradeRow) => {
  modalError.value = '';
  isEditingCollaborator.value = true;
  editingGradeId.value = row.grade_id;
  editingGradeStatusOriginal.value = row.grade_status || 'Rascunho';
  editingRowFallback.value = row;
  criarForm.funcionario_id = Number(row.funcionario_id);
  
  // Garantir que a unidade corresponda à da linha clicada ou à UORG selecionada na tela
  const unidId = row.unidade_id ? Number(row.unidade_id) : (selectedUnidadeId.value || (unidadesDisponiveis.value[0]?.id || unidades.value[0]?.id || 1));
  criarForm.unidade_id = unidId;

  // Garantir resolução do posto de serviço a partir do filtro de posto ativo na tela, da grade ou da lotação
  const lotacaoAtual = row.lotacoes_info?.find(l => Number(l.unidade_id) === unidId);
  const postoNomeEncontrado = (row as any).posto_nome || lotacaoAtual?.posto_nome;
  const postoObj = postoNomeEncontrado ? todosPostos.value.find(p => p.nome === postoNomeEncontrado) : null;
  const resolvedPosto =
    (selectedPostoId.value ? Number(selectedPostoId.value) : null) ||
    (row as any).posto_id ||
    (postoObj ? postoObj.id : (lotacaoAtual ? (todosPostos.value.find(p => p.nome === lotacaoAtual.posto_nome)?.id || null) : null));
  criarForm.posto_id = resolvedPosto;

  criarForm.mes = selectedMes.value;
  criarForm.ano = selectedAno.value;
  criarForm.status = row.grade_status || 'Rascunho';
  criarForm.carga_horaria_informada =
    row.carga_horaria_informada !== null && row.carga_horaria_informada !== undefined
      ? String(row.carga_horaria_informada)
      : '';
  criarForm.observacao = row.observacao || '';

  // Buscar dados completos e atualizados do funcionário pela API se disponível
  try {
    const resFunc = await api.get(`/api/funcionarios/${row.funcionario_id}`);
    if (resFunc.data) {
      const idx = todosFuncionarios.value.findIndex(f => f.id === Number(row.funcionario_id));
      if (idx > -1) {
        todosFuncionarios.value[idx] = resFunc.data;
      } else {
        todosFuncionarios.value.push(resFunc.data);
      }
    }
  } catch (e) {
    console.warn('Não foi possível buscar dados adicionais do funcionário:', e);
  }

  // Garantir que o posto selecionado exista no combo do colaborador (quando possuir postos vinculados)
  if (postosVinculadosAoColaboradorModal.value.length > 0) {
    const postoMatch = postosVinculadosAoColaboradorModal.value.find(p => Number(p.id) === Number(criarForm.posto_id));
    if (!postoMatch) {
      criarForm.posto_id = postosVinculadosAoColaboradorModal.value[0].id;
      if (postosVinculadosAoColaboradorModal.value[0].uorg_id) {
        criarForm.unidade_id = postosVinculadosAoColaboradorModal.value[0].uorg_id;
      }
    }
  }

  // Carrega especificamente a grade do posto selecionado (ou deixa em branco para inclusão naquele posto caso ainda não tenha grade nele, sem misturar nem apagar outros postos)
  await carregarGradeDoPostoNoModal(
    Number(row.funcionario_id),
    Number(criarForm.unidade_id),
    criarForm.posto_id ? Number(criarForm.posto_id) : null
  );
  showCriarModal.value = true;
};

const setupCriarDias = () => {
  const numDias = totalDiasMesCriar.value;
  const diasList: CriarDiaItem[] = [];
  for (let d = 1; d <= numDias; d++) {
    const emFerias = isDiaFeriasColaborador(d);
    diasList.push({
      dia: d,
      legenda_sigla: emFerias ? 'FE' : '',
      descricao: emFerias ? 'Férias' : undefined,
      is_ferias: emFerias
    });
  }
  criarDias.value = diasList;
};

const applyQuickFill = (mode: 'weekdays' | 'all') => {
  if (!quickFillSigla.value) {
    alert('Selecione primeiro uma sigla para aplicar.');
    return;
  }
  const feriados = feriadosMesCriarMap.value;
  criarDias.value.forEach(d => {
    if (isDomingoFeriasColaborador(d.dia)) {
      d.legenda_sigla = '';
      d.descricao = undefined;
      d.is_ferias = false;
      return;
    }
    if (d.is_ferias || isDiaFeriasColaborador(d.dia)) {
      d.legenda_sigla = 'FE';
      d.descricao = 'Férias';
      d.is_ferias = true;
      return;
    }
    const isWk = isWeekendInMes(d.dia, criarForm.mes, criarForm.ano);
    const isFeriado = feriadosOficiaisMesCriarSet.value.has(d.dia);

    if (mode === 'all') {
      d.legenda_sigla = quickFillSigla.value;
      d.descricao = undefined;
    } else if (mode === 'weekdays') {
      if (isWk) {
        d.legenda_sigla = 'F'; // Folga no fim de semana
        d.descricao = undefined;
      } else {
        if (isFeriado && respeitarFeriadosDiarista.value) {
          // Para colaboradores Diaristas em dias de feriado oficial: folga de feriado
          d.legenda_sigla = 'FR';
          d.descricao = `Feriado: ${feriados[d.dia]}`;
        } else {
          d.legenda_sigla = quickFillSigla.value;
          d.descricao = undefined;
        }
      }
    }
  });
};

const clearAllDias = () => {
  criarDias.value.forEach(d => {
    if (isDomingoFeriasColaborador(d.dia)) {
      d.legenda_sigla = '';
      d.descricao = undefined;
      d.is_ferias = false;
      return;
    }
    if (d.is_ferias || isDiaFeriasColaborador(d.dia)) {
      d.legenda_sigla = 'FE';
      d.descricao = 'Férias';
      d.is_ferias = true;
    } else {
      d.legenda_sigla = '';
    }
  });
};

const closeCriarModal = () => {
  showCriarModal.value = false;
  isEditingCollaborator.value = false;
};

const saveCriarGrade = async () => {
  modalError.value = '';

  if (!criarForm.funcionario_id) {
    modalError.value = 'Selecione um colaborador.';
    return;
  }
  if (!criarForm.unidade_id) {
    modalError.value = 'Selecione uma unidade.';
    return;
  }

  const chInformadaRaw = String(criarForm.carga_horaria_informada ?? '').replace(',', '.').trim();
  const chInformadaNum = Number(chInformadaRaw);
  if (!chInformadaRaw || Number.isNaN(chInformadaNum) || chInformadaNum <= 0) {
    modalError.value = 'Informe a Carga Horária mensal do colaborador (valor maior que zero) antes de salvar a escala.';
    if (modalBodyRef.value) {
      modalBodyRef.value.scrollTop = 0;
    }
    return;
  }
  const chInformadaFinal = Math.round(chInformadaNum * 10) / 10;

  // Validar que nenhum dia compreendido no período de férias vigente recebeu outra escala diferente de 'FE'
  const diaConflitoFerias = criarDias.value.find(d => {
    if (!isDiaFeriasColaborador(d.dia)) return false;
    const s = (d.legenda_sigla || '').trim().toUpperCase();
    return s !== '' && s !== 'FE' && !s.startsWith('FE');
  });
  if (diaConflitoFerias) {
    modalError.value = `Não é permitida a inclusão da escala '${diaConflitoFerias.legenda_sigla}' no Dia ${diaConflitoFerias.dia}, pois a data está compreendida no período de férias vigente do colaborador.`;
    if (modalBodyRef.value) {
      modalBodyRef.value.scrollTop = 0;
    }
    return;
  }

  // Garantir 'FE' em todos os dias compreendidos no período de férias vigente
  criarDias.value.forEach(d => {
    if (isDomingoFeriasColaborador(d.dia)) {
      d.legenda_sigla = '';
      d.descricao = undefined;
      d.is_ferias = false;
      return;
    }
    if (d.is_ferias || isDiaFeriasColaborador(d.dia)) {
      d.legenda_sigla = 'FE';
      d.descricao = 'Férias';
      d.is_ferias = true;
    }
  });

  // Comparação da carga horária calculada (soma dos dias) com a carga horária informada:
  // salva normalmente e informa ao usuário em caso de divergência.
  const horasEscaladasSnap = computedHorasCriarModal.value.horasEscaladas;
  const excedenteSnap = Math.max(0, Math.round((horasEscaladasSnap - chInformadaFinal) * 10) / 10);
  const saldoSnap = Math.max(0, Math.round((chInformadaFinal - horasEscaladasSnap) * 10) / 10);
  const possuiExcedenteCH = excedenteSnap > 0;
  const possuiDeficitCH = saldoSnap > 0;

  saving.value = true;

  const diasPayload = criarDias.value
    .filter(d => d.legenda_sigla && d.legenda_sigla.trim() !== '')
    .map(d => ({
      dia: Number(d.dia),
      legenda_sigla: d.legenda_sigla.toUpperCase().trim(),
      descricao: d.descricao
    }));

  try {
    const savedUnidadeId = Number(criarForm.unidade_id);
    const savedMes = Number(criarForm.mes);
    const savedAno = Number(criarForm.ano);

    if (editingGradeId.value) {
      const statusParaSalvar = isPostoScopedManager.value ? 'Rascunho' : (editingGradeStatusOriginal.value || 'Rascunho');
      await gradeService.updateGrade(Number(editingGradeId.value), {
        posto_id: criarForm.posto_id ? Number(criarForm.posto_id) : null,
        status: statusParaSalvar,
        carga_horaria_informada: chInformadaFinal,
        observacao: criarForm.observacao,
        permitir_excedente: true,
        dias: diasPayload
      });
      if (possuiExcedenteCH) {
        showToast(
          `Escala atualizada! Aviso: carga horária calculada (${horasEscaladasSnap}h) excede a informada (${chInformadaFinal}h) em +${excedenteSnap}h.`,
          'warning'
        );
      } else if (possuiDeficitCH) {
        showToast(
          `Escala atualizada! Aviso: divergência de carga horária (${horasEscaladasSnap}h calculadas para ${chInformadaFinal}h informadas — faltam ${saldoSnap}h).`,
          'warning'
        );
      } else {
        showToast('Escala atualizada com sucesso!');
      }
    } else {
      await gradeService.createGrade({
        funcionario_id: Number(criarForm.funcionario_id),
        unidade_id: savedUnidadeId,
        posto_id: criarForm.posto_id ? Number(criarForm.posto_id) : null,
        mes: savedMes,
        ano: savedAno,
        status: 'Rascunho',
        carga_horaria_informada: chInformadaFinal,
        observacao: criarForm.observacao,
        permitir_excedente: true,
        dias: diasPayload
      });
      if (possuiExcedenteCH) {
        showToast(
          `Nova escala salva! Aviso: carga horária calculada (${horasEscaladasSnap}h) excede a informada (${chInformadaFinal}h) em +${excedenteSnap}h.`,
          'warning'
        );
      } else if (possuiDeficitCH) {
        showToast(
          `Nova escala salva! Aviso: divergência de carga horária (${horasEscaladasSnap}h calculadas para ${chInformadaFinal}h informadas — faltam ${saldoSnap}h).`,
          'warning'
        );
      } else {
        showToast('Nova escala salva com sucesso!');
      }
    }

    // Sincroniza a tela principal com a unidade, mês e ano da escala recém-salva
    // para garantir que a linha do colaborador apareça imediatamente preenchida
    selectedUnidadeId.value = savedUnidadeId;
    selectedMes.value = savedMes;
    selectedAno.value = savedAno;

    closeCriarModal();
    await fetchData();
  } catch (err: any) {
    console.error('Erro ao salvar escala:', err);
    if (err.response?.data?.detail) {
      modalError.value = err.response.data.detail;
    } else {
      modalError.value = 'Erro ao salvar a escala. Verifique as informações e tente novamente.';
    }
    // Rola o modal até o topo para garantir que o usuário veja o alerta de erro imediatamente
    if (modalBodyRef.value) {
      modalBodyRef.value.scrollTop = 0;
    }
  } finally {
    saving.value = false;
  }
};

// ==========================================
// MODAL 2: COPIAR GRADE
// ==========================================
const showCopiarModal = ref(false);
const copiando = ref(false);
const copiarError = ref('');
const searchDestinoNome = ref('');
const loadingTargetGrades = ref(false);
const targetFuncionariosComGrade = ref<Set<number>>(new Set());

const copiarForm = reactive({
  source_func_id: 0,
  source_func_ids: [] as number[],
  source_unidade_id: 1,
  source_mes: 1,
  source_ano: 2026,
  target_func_ids: [] as number[],
  target_unidade_id: 1,
  target_posto_id: null as number | null,
  target_mes: 1,
  target_ano: 2026
});

const resumoAlinhamentoCopia = computed(() => {
  const sMes = Number(copiarForm.source_mes);
  const sAno = Number(copiarForm.source_ano);
  const tMes = Number(copiarForm.target_mes);
  const tAno = Number(copiarForm.target_ano);
  if (sMes === tMes && sAno === tAno) {
    return 'Mesmo mês/ano selecionado — cópia direta dia a dia mantendo o calendário atual.';
  }
  const diasCompletos = ['Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado'];
  const srcFirstDow = new Date(sAno, sMes - 1, 1).getDay();
  const tgtFirstDow = new Date(tAno, tMes - 1, 1).getDay();
  const startSrcDay = 1 + ((tgtFirstDow - srcFirstDow + 7) % 7);
  const diaFormatado = String(startSrcDay).padStart(2, '0');
  const artigo = (tgtFirstDow === 0 || tgtFirstDow === 6) ? 'do 1º' : 'da 1ª';
  return `O dia 01/${String(tMes).padStart(2, '0')}/${tAno} (${diasCompletos[tgtFirstDow]}) será preenchido a partir ${artigo} ${diasCompletos[tgtFirstDow]} da origem (dia ${diaFormatado}/${String(sMes).padStart(2, '0')}/${sAno}), mantendo cada dia da semana alinhado (Seg–Dom), ciclos de plantão e respeitando férias e feriados do mês destino.`;
});

// Colaboradores que têm grade/escala cadastrada no mês de origem, respeitando os filtros ativos
const funcionariosOrigemDisponiveis = computed(() => {
  let list = [...matrixData.value.filter(r => r.grade_id)];

  // Respeita filtro de Cargo / Categoria ativo na tela
  if (selectedCargoId.value) {
    const targetCid = Number(selectedCargoId.value);
    list = list.filter(r => Number(r.cargo_id) === targetCid);
  }

  // Respeita filtro de Posto de Serviço ativo na tela
  if (selectedPostoId.value) {
    const targetPid = Number(selectedPostoId.value);
    list = list.filter(r => {
      if (r.posto_id && Number(r.posto_id) === targetPid) return true;
      if (r.lotacoes_info && r.lotacoes_info.some((l: any) => l.posto_id === targetPid)) return true;
      const matchingPosto = todosPostos.value.find(p => p.id === targetPid);
      if (matchingPosto && r.posto_nome && r.posto_nome.trim().toLowerCase() === matchingPosto.nome.trim().toLowerCase()) return true;
      return false;
    });
  }

  return list.sort((a, b) => 
    (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' })
  );
});

// Lista de colaboradores filtrada pelo campo de pesquisa dentro do modal
const listaOrigemFiltradaParaCopia = computed(() => {
  const query = searchDestinoNome.value.trim().toLowerCase();
  if (!query) {
    return funcionariosOrigemDisponiveis.value;
  }
  return funcionariosOrigemDisponiveis.value.filter(f => {
    const nome = (f.nome || '').toLowerCase();
    const matricula = (f.matricula || '').toLowerCase();
    const cargo = (f.cargo || '').toLowerCase();
    const posto = (f.posto_nome || '').toLowerCase();
    return nome.includes(query) || matricula.includes(query) || cargo.includes(query) || posto.includes(query);
  });
});

const allOrigemFiltradosSelected = computed(() => {
  const list = listaOrigemFiltradaParaCopia.value;
  return list.length > 0 && list.every(f => copiarForm.source_func_ids.includes(Number(f.funcionario_id)));
});

const toggleSelectAllOrigem = () => {
  const list = listaOrigemFiltradaParaCopia.value;
  if (allOrigemFiltradosSelected.value) {
    const filteredIds = new Set(list.map(f => Number(f.funcionario_id)));
    copiarForm.source_func_ids = copiarForm.source_func_ids.filter(id => !filteredIds.has(id));
  } else {
    const currentIds = new Set(copiarForm.source_func_ids);
    list.forEach(f => currentIds.add(Number(f.funcionario_id)));
    copiarForm.source_func_ids = Array.from(currentIds);
  }
};

const selecionarTodosFiltradosOrigem = () => {
  const ids = funcionariosOrigemDisponiveis.value.map(f => Number(f.funcionario_id));
  copiarForm.source_func_ids = ids;
};

const carregarFuncionariosDestinoComGrade = async () => {
  if (!showCopiarModal.value) return;
  loadingTargetGrades.value = true;
  try {
    const res = await gradeService.getMatrix({
      mes: Number(copiarForm.target_mes),
      ano: Number(copiarForm.target_ano),
      unidade_id: copiarForm.target_unidade_id ? Number(copiarForm.target_unidade_id) : undefined,
      posto_id: copiarForm.target_posto_id ? Number(copiarForm.target_posto_id) : undefined,
      cargo_id: selectedCargoId.value ? Number(selectedCargoId.value) : undefined
    });
    const comGrade = new Set<number>();
    res.forEach(r => {
      if (r.grade_id) {
        comGrade.add(Number(r.funcionario_id));
      }
    });
    targetFuncionariosComGrade.value = comGrade;
  } catch (error) {
    console.error('Erro ao carregar grades existentes no destino:', error);
  } finally {
    loadingTargetGrades.value = false;
  }
};

watch(
  [() => copiarForm.target_mes, () => copiarForm.target_ano, () => copiarForm.target_unidade_id, () => copiarForm.target_posto_id],
  () => {
    if (showCopiarModal.value) {
      carregarFuncionariosDestinoComGrade();
    }
  }
);

// Postos da Unidade Alvo selecionada no modal de cópia
const postosDaUnidadeAlvo = computed(() => {
  const unidId = Number(copiarForm.target_unidade_id);
  if (!unidId) return [];
  return todosPostos.value
    .filter(p => Number(p.uorg_id || p.unidade_id) === unidId)
    .sort((a, b) => (a.nome || '').localeCompare(b.nome || '', 'pt-BR', { sensitivity: 'base' }));
});

const openCopiarModal = async () => {
  copiarError.value = '';
  searchDestinoNome.value = '';
  copiarForm.source_unidade_id = selectedUnidadeId.value || (unidadesDisponiveis.value[0]?.id || unidades.value[0]?.id || 1);
  copiarForm.source_mes = selectedMes.value;
  copiarForm.source_ano = selectedAno.value;
  copiarForm.target_unidade_id = selectedUnidadeId.value || (unidadesDisponiveis.value[0]?.id || unidades.value[0]?.id || 1);
  copiarForm.target_posto_id = selectedPostoId.value ? Number(selectedPostoId.value) : null;

  // Próximo mês por padrão
  let proxMes = selectedMes.value + 1;
  let proxAno = selectedAno.value;
  if (proxMes > 12) {
    proxMes = 1;
    proxAno += 1;
  }
  copiarForm.target_mes = proxMes;
  copiarForm.target_ano = proxAno;

  // Inicialmente marca todos os colaboradores filtrados com escala na tela para serem copiados
  const idsOrigem = funcionariosOrigemDisponiveis.value.map(f => Number(f.funcionario_id));
  copiarForm.source_func_ids = idsOrigem;
  copiarForm.target_func_ids = [...idsOrigem];

  showCopiarModal.value = true;
  await carregarFuncionariosDestinoComGrade();
};

const closeCopiarModal = () => {
  showCopiarModal.value = false;
  searchDestinoNome.value = '';
};

const executeCopiarGrade = async () => {
  if (copiarForm.source_func_ids.length === 0) {
    copiarError.value = 'Selecione ao menos um colaborador para copiar a escala.';
    return;
  }

  copiando.value = true;
  copiarError.value = '';

  try {
    const funcs = copiarForm.source_func_ids.map(Number);
    await gradeService.copyGrade({
      source_func_ids: funcs,
      source_unidade_id: Number(copiarForm.source_unidade_id),
      source_mes: Number(copiarForm.source_mes),
      source_ano: Number(copiarForm.source_ano),
      target_func_ids: funcs,
      target_unidade_id: Number(copiarForm.target_unidade_id),
      target_posto_id: copiarForm.target_posto_id ? Number(copiarForm.target_posto_id) : undefined,
      target_mes: Number(copiarForm.target_mes),
      target_ano: Number(copiarForm.target_ano)
    });

    closeCopiarModal();
    // Muda a visualização para o mês/ano de destino para conferir as escalas geradas
    selectedMes.value = Number(copiarForm.target_mes);
    selectedAno.value = Number(copiarForm.target_ano);
    if (copiarForm.target_unidade_id) {
      selectedUnidadeId.value = Number(copiarForm.target_unidade_id);
    }
    toastMessage.value = `${funcs.length} escala(s) copiada(s) com sucesso para ${mesesNomes[copiarForm.target_mes - 1]}/${copiarForm.target_ano}!`;
    setTimeout(() => {
      toastMessage.value = '';
    }, 4500);

    await fetchData();
  } catch (err: any) {
    if (err.response?.data?.detail) {
      copiarError.value = err.response.data.detail;
    } else {
      copiarError.value = 'Erro ao copiar as escalas.';
    }
  } finally {
    copiando.value = false;
  }
};

// ==========================================
// Lifecycle Hook
// ==========================================
let tableResizeObserver: ResizeObserver | null = null;

watch([() => matrixData.value.length, () => totalDiasMes.value], () => {
  syncScrollWidth();
});

onMounted(async () => {
  await fetchAuxiliaryData();
  await fetchData();

  nextTick(() => {
    syncScrollWidth();
    if (matrixTableRef.value && typeof ResizeObserver !== 'undefined') {
      tableResizeObserver = new ResizeObserver(() => {
        syncScrollWidth();
      });
      tableResizeObserver.observe(matrixTableRef.value);
    }
  });

  window.addEventListener('resize', syncScrollWidth);
});

onUnmounted(() => {
  window.removeEventListener('resize', syncScrollWidth);
  if (tableResizeObserver) {
    tableResizeObserver.disconnect();
    tableResizeObserver = null;
  }
});
</script>

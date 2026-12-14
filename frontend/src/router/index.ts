import { createRouter, createWebHistory, NavigationGuardNext } from 'vue-router';
import { useAuthStore } from '../stores/auth';
import Home from '../views/Home.vue';
import Login from '../views/Login.vue';
import Admin from '../views/Admin.vue';

import Exemplos from '../views/Exemplos.vue';
import Pacientes from '../views/Pacientes.vue';
import Grade from '../views/Grade.vue';
import Legendas from '../views/Legendas.vue';
import Escalas from '../views/Escalas.vue';

import Funcionarios from '../views/Funcionarios.vue';

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home,
  },
  {
    path: '/login',
    name: 'Login',
    component: Login,
    meta: { layout: 'LoginLayout' },
  },
  {
    path: '/consulta-publica',
    alias: ['/publica', '/consulta'],
    name: 'ConsultaPublica',
    component: () => import('../views/ConsultaPublica.vue'),
    meta: { isPublic: true, layout: 'PublicLayout' },
  },
  {
    path: '/admin',
    name: 'Admin',
    component: Admin,
    meta: { requiresAuth: true, requiresAdmin: true },
  },
  {
    path: '/audit-logs',
    name: 'Auditoria',
    component: () => import('../views/AuditLogs.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
  },

  {
    path: '/exemplos',
    name: 'Exemplos',
    component: Exemplos,
  },
  {
    path: '/grade',
    alias: '/escala',
    name: 'Escala',
    component: Grade,
  },
  {
    path: '/legendas',
    name: 'Legendas',
    component: Legendas,
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true },
  },
  {
    path: '/escalas',
    name: 'Escalas',
    component: Escalas,
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true },
  },
  {
    path: '/cargos',
    name: 'Cargos',
    component: () => import('../views/Cargos.vue'),
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true },
  },
  {
    path: '/vinculos',
    name: 'Vinculos',
    component: () => import('../views/Vinculos.vue'),
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true },
  },
  {
    path: '/organizacao',
    name: 'Organizacao',
    component: () => import('../views/Organizacao.vue'),
    meta: { requiresAuth: true, denyPosto: true },
  },
  {
    path: '/funcionarios',
    name: 'Funcionarios',
    component: Funcionarios,
    meta: { requiresAuth: true, denyPosto: true },
  },
  {
    path: '/feriados',
    name: 'Feriados',
    component: () => import('../views/Feriados.vue'),
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true },
  },
  {
    path: '/gerentes',
    name: 'Gerentes',
    component: () => import('../views/Gerentes.vue'),
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true }
  },
  {
    path: '/painel-divgp',
    name: 'PainelDivgp',
    component: () => import('../views/PainelDivgp.vue'),
    meta: { requiresAuth: true, requiresDivgpOrAdmin: true }
  },
  {
    path: '/painel-digp',
    redirect: '/painel-divgp'
  },
  {
    path: '/pacientes',
    name: 'Pacientes',
    component: Pacientes,
    meta: { requiresAuth: true },
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  linkActiveClass: 'bg-paper-active-link',
  linkExactActiveClass: 'bg-paper-active-link',
});

router.beforeEach(async (to, _from, next: NavigationGuardNext) => {
  const authStore = useAuthStore();

  // Rotas de consulta pública não exigem login
  if (to.meta.isPublic) {
    return next();
  }

  // Se a rota for Login e o usuário já estiver autenticado, vai para a página inicial
  if (to.name === 'Login') {
    if (authStore.isAuthenticated) {
      return next({ name: 'Home' });
    }
    return next();
  }

  // Todas as rotas do sistema requerem autenticação obrigatória
  if (!authStore.isAuthenticated) {
    return next({ name: 'Login', query: { redirect: to.fullPath } });
  }

  // Se a rota requerer perfil Administrador do sistema (Logs & Auditoria, Backup)
  if (to.meta.requiresAdmin) {
    if (!authStore.user && authStore.accessToken) {
      await authStore.fetchUser();
    }
    if (!authStore.isSystemAdmin) {
      return next({ name: 'Home' });
    }
  }

  // Se a rota requerer perfil Administrador ou Gerente DIVGP (Feriados, Códigos de Escala, Legendas, Cargos)
  if (to.meta.requiresDivgpOrAdmin) {
    if (!authStore.user && authStore.accessToken) {
      await authStore.fetchUser();
    }
    if (!authStore.isDivgp) {
      return next({ name: 'Home' });
    }
  }

  // Se a rota for bloqueada para Chefe/Supervisor de Posto de Serviço (Unidades Organizacionais e Colaboradores)
  if (to.meta.denyPosto) {
    if (!authStore.user && authStore.accessToken) {
      await authStore.fetchUser();
    }
    if (authStore.isPostoOnly) {
      return next({ name: 'Home' });
    }
  }

  next();
});

export default router;

import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import api from '../services/api';

interface User {
  username: string;
  groups: string[];
  gerencia_nivel?: string;
  is_divgp_gerente?: boolean;
  is_system_admin?: boolean;
  has_explicit_gerencia?: boolean;
  givenName?: string[];
  userPrincipalName?: string[];
  title?: string[];
  department?: string[];
  employeeNumber?: string[];
}

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref(localStorage.getItem('accessToken') || null);
  
  // Recupera dados do usuário salvos no localStorage (se houver)
  const savedUser = localStorage.getItem('authUser');
  let initialUser: User | null = null;
  if (savedUser) {
    try {
      initialUser = JSON.parse(savedUser);
    } catch {
      initialUser = null;
    }
  }
  const user = ref<User | null>(initialUser);

  const isAuthenticated = computed(() => !!accessToken.value);

  // Perfil Administrador do Sistema (exclusivo TI/SETISD sem gerência local restritiva, ou conta admin/root)
  const isSystemAdmin = computed(() => {
    if (!user.value) return false;
    const uname = (user.value.username || "").toLowerCase();
    if (uname === "admin" || uname === "root") return true;
    if (typeof user.value.is_system_admin === "boolean") {
      return user.value.is_system_admin;
    }
    if (user.value.has_explicit_gerencia && !["DIVGP_ADMIN", "DIGP_ADMIN"].includes(user.value.gerencia_nivel || "")) {
      return false;
    }
    const ADMIN_GROUP = "GLO-SEC-HCPE-SETISD";
    return user.value.groups?.includes(ADMIN_GROUP) || false;
  });

  const isAdmin = computed(() => {
    if (!user.value) return false;
    if (isSystemAdmin.value) return true;
    if (user.value.has_explicit_gerencia) {
      return (
        user.value.is_divgp_gerente === true ||
        user.value.gerencia_nivel === "DIVGP_ADMIN" ||
        user.value.gerencia_nivel === "DIGP_ADMIN"
      );
    }
    return (
      user.value.is_divgp_gerente === true ||
      user.value.gerencia_nivel === "DIVGP_ADMIN" ||
      user.value.gerencia_nivel === "DIGP_ADMIN" ||
      user.value.groups?.includes("DIVGP") ||
      user.value.groups?.includes("DIVGP.") ||
      user.value.groups?.includes("DIGP") ||
      false
    );
  });

  const isDivgp = computed(() => {
    return isAdmin.value;
  });

  // Perfil exclusivo de Chefe/Supervisor de Posto de Serviço (sem acesso aos menus Unidades Organizacionais e Colaboradores)
  const isPostoOnly = computed(() => {
    if (!user.value) return false;
    if (isAdmin.value || isDivgp.value) return false;
    return (user.value.gerencia_nivel || "").toUpperCase() === "POSTO";
  });

  const canAccessOrganizacaoEColaboradores = computed(() => {
    return !isPostoOnly.value;
  });

  function setToken(token: string) {
    accessToken.value = token;
    localStorage.setItem('accessToken', token);
  }

  function clearToken() {
    accessToken.value = null;
    localStorage.removeItem('accessToken');
    localStorage.removeItem('authUser');
    user.value = null;
  }

  function setUser(userData: User | null) {
    user.value = userData;
    if (userData) {
      localStorage.setItem('authUser', JSON.stringify(userData));
    } else {
      localStorage.removeItem('authUser');
    }
  }

  async function fetchUser() {
    if (!accessToken.value) {
      setUser(null);
      return;
    }
    try {
      const { data } = await api.get('/api/users/me');
      setUser(data);
    } catch (error) {
      console.error("Failed to fetch user info:", error);
      clearToken(); // Clear token if user info fetch fails
    }
  }

  async function login(username: string, password: string, rememberMe: boolean) {
    const params = new URLSearchParams();
    params.append('username', username);
    params.append('password', password);
    if (rememberMe) {
      params.append('remember_me', 'true');
    }

    const { data } = await api.post('/api/login', params, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    });
    setToken(data.access_token);
    await fetchUser(); // Fetch user info immediately after login
  }

  async function logout(router?: any) {
    try {
      await api.post('/api/logout');
    } catch (error) {
      console.error("Logout failed, but clearing token anyway.", error);
    } finally {
      clearToken();
      if (router) {
        router.push({ name: 'Login' });
      }
    }
  }

  async function initializeAuth() {
    if (accessToken.value) {
      // If a token exists in localStorage, validate it by fetching user info
      await fetchUser();
    } else {
      // If no token, try to get a new one using the refresh token cookie
      try {
        const { data } = await api.post('/api/token/refresh');
        if (data.access_token) {
          setToken(data.access_token);
          await fetchUser(); // Fetch user info with the new token
        }
      } catch (error) {
        // It's okay if this fails - it just means the user doesn't have a valid refresh token
        console.log("No valid refresh token found.");
      }
    }
  }

  return { 
    accessToken, 
    user, 
    isAuthenticated, 
    isSystemAdmin,
    isAdmin, 
    isDivgp,
    isPostoOnly,
    canAccessOrganizacaoEColaboradores,
    login, 
    logout,
    setToken,
    clearToken,
    fetchUser,
    initializeAuth
  };
});

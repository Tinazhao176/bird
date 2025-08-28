import { createRouter, createWebHistory } from 'vue-router';
import Login from '../views/Login.vue';
import Dashboard from '../views/Dashboard.vue';
import Results from '../views/Results.vue';
import DeleteFiles from '../views/DeleteFiles.vue';

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/results',
    name: 'Results',
    component: Results,
    meta: { requiresAuth: true }
  },
  {
    path: '/delete',
    name: 'DeleteFiles',
    component: DeleteFiles,
    meta: { requiresAuth: true }
  }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

// 导航守卫，检查认证状态
router.beforeEach((to, from, next) => {
  if (to.matched.some(record => record.meta.requiresAuth)) {
    // 检查是否有认证token
    const authToken = localStorage.getItem('authToken');
    if (!authToken) {
      next('/login');
    } else {
      // 可选：验证token是否有效
      next();
    }
  } else {
    next();
  }
});

export default router;
import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'

const routes = [
  {
    path: '/',
    name: 'home',
    component: HomeView,
    meta: {
      fullWidth: true
    }
  },
  {
    path: '/nodes',
    name: 'nodes',
    component: () => import('../views/NodesView.vue')
  },
  {
    path: '/metrics',
    component: () => import('../views/metrics/MetricLayout.vue'),
    meta: {
      fullWidth: true
    },
    children: [
      {
        path: '',
        redirect: '/metrics/definitions'
      },
      {
        path: 'definitions',
        name: 'metric-definitions',
        component: () => import('../views/metrics/MetricDefinitionsView.vue'),
        meta: {
          fullWidth: true
        }
      },
      {
        path: 'definitions/new',
        name: 'metric-definition-create',
        component: () => import('../views/metrics/MetricCreateView.vue'),
        meta: {
          fullWidth: true
        }
      },
      {
        path: 'cards',
        name: 'metric-cards',
        component: () => import('../views/metrics/MetricCardsView.vue'),
        meta: {
          fullWidth: true
        }
      },
      {
        path: 'analyze/metric/:id',
        name: 'metric-analysis',
        component: () => import('../views/metrics/MetricAnalysisView.vue'),
        meta: {
          fullWidth: true,
          sourceType: 'metric'
        }
      },
      {
        path: 'analyze/card/:id',
        name: 'metric-card-analysis',
        component: () => import('../views/metrics/MetricAnalysisView.vue'),
        meta: {
          fullWidth: true,
          sourceType: 'card'
        }
      }
    ]
  },
  {
    path: '/data-dashboard',
    name: 'data-dashboard',
    component: () => import('../views/metrics/MetricDashboardView.vue'),
    meta: {
      fullWidth: true
    }
  },
  {
    path: '/meta',
    component: () => import('../views/meta/MetaLayout.vue'),
    meta: {
      fullWidth: true
    },
    children: [
      {
        path: '',
        redirect: '/meta/schemas'
      },
      {
        path: 'schemas',
        name: 'meta-schemas',
        component: () => import('../views/meta/MetaSchemasView.vue'),
        meta: {
          fullWidth: true
        }
      },
      {
        path: 'tables',
        name: 'meta-tables',
        component: () => import('../views/meta/MetaTablesView.vue'),
        meta: {
          fullWidth: true
        }
      },
      {
        path: 'fields',
        name: 'meta-fields',
        component: () => import('../views/meta/MetaFieldsView.vue'),
        meta: {
          fullWidth: true
        }
      }
    ]
  },
  {
    path: '/about',
    name: 'about',
    component: () => import('../views/AboutView.vue')
  }
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes
})

export default router

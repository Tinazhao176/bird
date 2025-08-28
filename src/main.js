import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './utils/aliyun-config' // 导入阿里云配置
createApp(App).use(router).mount('#app')

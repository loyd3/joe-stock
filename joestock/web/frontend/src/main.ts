import { createApp } from 'vue';
import { createPinia } from 'pinia';
import ElementPlus from 'element-plus';
import zhCn from 'element-plus/es/locale/lang/zh-cn';
import 'element-plus/dist/index.css';
import '@/styles/base.scss';
// @ts-ignore
import * as echarts from 'echarts';
// @ts-ignore
import ECharts from 'vue-echarts';

import App from './App.vue';
import router from './router';

const app = createApp(App);

// 配置 vue-echarts
// vue-echarts 6.x 需要提供 ECharts 实例
app.component('v-chart', ECharts);
app.provide('echarts', echarts);

app.use(createPinia());
app.use(router);
app.use(ElementPlus, { locale: zhCn });

app.mount('#app');


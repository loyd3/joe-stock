<template>
  <!--
    IntroductionView - 功能导览视图
    用途：展示平台功能介绍和使用指南
    功能：
    - 平台概览和核心功能介绍
    - 功能模块卡片展示
    - 快速导航到首页
    - 统计数据展示
  -->
  <div class="introduction-view">
    <!-- 顶部横幅：平台介绍 -->
    <el-card shadow="always" class="hero-card">
      <div class="hero-content">
        <div>
          <p class="hero-tagline">joestock · 功能导览</p>
          <h2>数据 + 指标 + 策略的一体化中枢</h2>
          <p class="hero-desc">
            joestock 通过多源数据抓取、指标计算与策略筛选，为二级市场研究提供可复用的流水线。
            新版前端以可视化卡片呈现，使学习曲线更平滑。
          </p>
          <el-space wrap>
            <el-button round @click="goHome">
              <i class="fa fa-home" /> 返回首页
            </el-button>
          </el-space>
        </div>
        <div class="hero-badges">
          <div v-for="badge in badges" :key="badge.label" class="hero-badge">
            <div class="value">{{ badge.value }}</div>
            <div class="label">{{ badge.label }}</div>
          </div>
        </div>
      </div>
    </el-card>

    <el-row :gutter="24" style="margin-top: 24px">
      <el-col v-for="section in sections" :key="section.title" :xs="24" :md="12">
        <el-card class="intro-section" shadow="hover">
          <template #header>
            <div class="section-header">
              <i :class="section.icon" />
              <span>{{ section.title }}</span>
            </div>
          </template>
          <p v-for="paragraph in section.paragraphs" :key="paragraph.slice(0, 24)">
            {{ paragraph }}
          </p>
          <el-space v-if="section.tags?.length" wrap>
            <el-tag v-for="tag in section.tags" :key="tag" size="small" effect="plain">
              {{ tag }}
            </el-tag>
          </el-space>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="24" style="margin-top: 24px">
      <el-col :xs="24" :lg="12">
        <el-card class="indicator-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <i class="fa fa-line-chart" />
              <span>技术指标支持（32 项）</span>
            </div>
          </template>
          <el-space wrap>
            <el-tag v-for="indicator in indicators" :key="indicator" effect="plain">
              {{ indicator }}
            </el-tag>
          </el-space>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="12">
        <el-card class="indicator-card" shadow="hover">
          <template #header>
            <div class="section-header">
              <i class="fa fa-sliders" />
              <span>买卖信号示例</span>
            </div>
          </template>
          <el-collapse accordion>
            <el-collapse-item
              v-for="rule in signalRules"
              :key="rule.title"
              :title="rule.title"
            >
              <ul class="rule-list">
                <li v-for="tip in rule.tips" :key="tip">{{ tip }}</li>
              </ul>
            </el-collapse-item>
          </el-collapse>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="kline-card" shadow="never">
      <template #header>
        <div class="section-header">
          <i class="fa fa-bar-chart" />
          <span>61 种 K 线形态识别（节选说明）</span>
        </div>
      </template>
      <el-alert
        type="info"
        show-icon
        description="识别结果以 +1 / 0 / -1 输出，对应买入、无形态、卖出信号。以下为各形态释义摘要，便于查阅。"
      />
      <div class="kline-content">
        <pre>{{ klinePatterns }}</pre>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
/**
 * IntroductionView 功能导览视图组件
 * 
 * 功能说明：
 * 本组件用于展示平台功能介绍和使用指南，帮助用户了解系统功能。
 * 
 * 核心功能：
 * 1. 平台介绍：
 *    - 展示平台核心理念
 *    - 统计数据展示
 * 
 * 2. 功能模块：
 *    - 数据抓取模块
 *    - 技术指标模块
 *    - 策略选股模块
 *    - 回测验证模块
 * 
 * 3. 快速导航：
 *    - 返回首页
 * 
 * 数据流向：
 * 1. 组件挂载时加载统计数据
 * 
 * 依赖API：
 * - fetchDashboardData: 获取仪表盘数据
 */

import { useRouter } from 'vue-router';

const router = useRouter();

/**
 * 返回首页
 */
const goHome = () => router.push('/');

const badges = [
  { label: '日线因子', value: '10 +' },
  { label: '技术指标', value: '32 +' },
  { label: 'K 线形态', value: '61' }
];

const sections = [
  {
    title: '一：股票每日数据',
    icon: 'fa fa-database',
    paragraphs: [
      '覆盖股票、ETF、行业与概念等多维度日线数据，内容包含行情、资金流、分红、龙虎榜、大宗交易等。',
      '抓取逻辑封装为独立模块，可扩展自定义数据源并保持调度一致。'
    ],
    tags: ['行情采集', '资金流', '基本面', '自定义扩展']
  },
  {
    title: '二：计算股票指标',
    icon: 'fa fa-calculator',
    paragraphs: [
      '基于 TA-Lib 与 pandas 计算，结合自研校准保证与同花顺/通信达等平台保持一致。',
      '内部支持批量/增量计算，并将结果透传给策略、图表与 API。'
    ],
    tags: ['TA-Lib', '批处理', '增量同步']
  },
  {
    title: '三：指标信号与策略',
    icon: 'fa fa-signal',
    paragraphs: [
      '针对 KDJ、RSI、CCI、CR、WR、VR 等指标，沉淀常见超买超卖规则以辅助择时。',
      '结合资金面与基本面字段，形成多因子策略库，可直接用于回测与行情筛选。'
    ],
    tags: ['超买/超卖', '多因子', '择时参考']
  },
  {
    title: '四：K 线形态识别',
    icon: 'fa fa-bar-chart',
    paragraphs: [
      '自带 61 种经典烛形识别模型，支持批量标注与信号权重配置。',
      '识别结果可作为风控、选股或自动交易系统的输入。'
    ],
    tags: ['烛形识别', '正/负信号', '策略联动']
  }
];

const indicators = [
  'MACD',
  'KDJ',
  'BOLL',
  'TRIX',
  'TRMA',
  'CR',
  'SMA',
  'RSI',
  'VR',
  'MAVR',
  'ROC',
  'DMI',
  'ADX',
  'ADXR',
  'WR',
  'CCI',
  'TR',
  'ATR',
  'DMA',
  'AMA',
  'OBV',
  'SAR',
  'PSY',
  'BRAR',
  'EMV',
  'BIAS',
  'TEMA',
  'MFI',
  'VWMA',
  'PPO',
  'WT',
  'Supertrend',
  'DPO',
  'VHF',
  'RVI',
  'FI',
  'ENE',
  'STOCHRSI'
];

const signalRules = [
  {
    title: 'KDJ 指标',
    tips: [
      'K＞80、D＞70、J＞90：处于超买区，宜落袋为安或减仓。',
      'K＜20、D＜30：处于超卖区，反弹概率上升，可关注低吸。'
    ]
  },
  {
    title: 'RSI 指标',
    tips: [
      '6 日 RSI 升破 80-90：短线见顶概率大。',
      '6 日 RSI 跌破 20-10：短线超卖，常见企稳反弹。'
    ]
  },
  {
    title: 'CCI 指标',
    tips: [
      'CCI＞+100：进入非常态超买区域，易出现回落。',
      'CCI＜-100：进入非常态超卖区域，可逢低布局。'
    ]
  },
  {
    title: 'CR / WR / VR 指标',
    tips: [
      'CR 下探 40 左右、WR 高于 80、VR 落在 40~70 常视为低估区。',
      'CR 突破 160、WR 低于 20、VR 超过 160 需警惕利润回吐。'
    ]
  }
];

const klinePatterns = String.raw`1、两只乌鸦：长阳后两根高开阴线，提示顶部。
2、三只乌鸦：连续三根阴线，收盘逼近低点，偏空。
3、三内部上涨/下跌：母子线 + 长K 组合，指向反转。
4、三线打击：三阳后忽然长阴，警示趋势结束。
5、三外部上涨/下跌：与三内部相反，第二日吞没前一日实体。
6、南方三星：三根实体较小的阴线，暗示下跌衰竭。
7、三个白兵：连续三根阳线，彰显多头控盘。
8、弃婴：跳空十字星夹在趋势顶/底，常见反转。
9、大敌当前：三根阳线逐渐缩短，上影拉长，需谨慎。
10、捉腰带线：低位阳柱无下影，常为企稳信号。
11、脱离：缺口 + 长阳（或长阴）组合，宣告趋势延续。
12、收盘缺影线：收盘价等于最高或最低，动能极强。
13、藏婴吞没：中继十字被前后实体包裹，易出现反转。
14、反击线：两根实体方向相反的秃线，互相抵消。
15、乌云压顶：高开后收于前日实体下方，见顶信号。
16、十字：开收相同，表征多空拉锯。
17、十字星：上下影有限，趋势可能拐点。
18、蜻蜓十字：只有长下影，底部反弹典型。
19、吞噬模式：第二日实体完全吞没前日实体，反转力度强。
20、十字暮星：顶端十字夹在阳阴之间，常见行情反转。
21、暮星：上涨末端出现小实体+阴线，偏空。
22、向上/下跳空并列阳线：缺口并列，趋势维持。
23、墓碑十字：只有长上影，顶部转折明显。
24、锤头：长下影小实体，底部止跌的常见形态。
25、上吊线：与锤头相似但出现在高位，需警惕。
26、母子线：第二日实体包在第一日之内，表示犹豫。
27、十字孕线：母子线升级版，第二日为十字。
28、风高浪大线：长影 + 小实体，波动加剧。
29、陷阱：看似突破却迅速回落，趋势延续。
30、修正陷阱：陷阱的缺口版本，强调跳空失败。
31、家鸽：颜色相同的母子线，趋势放缓。
32、三胞胎乌鸦：上涨中出现三根阴线，多头需小心。
33、颈内线：低位阴阳组合，提示下跌延续。
34、倒锤头：长上影出现在底部，需等待确认。
35、反冲形态：两根秃线方向相反并伴随跳空。
36、长缺影反冲：反冲形态但影线更长，信号更强。
37、梯底：三阴之后出现倒锤头与长阳，底部结构。
38、长脚十字：极长影线，表达市场犹豫不决。
39、长蜡烛：大实体无影线，单日趋势极明显。
40、光头光脚：上下无影，代表单边拉升或下挫。
41、相同低价：连续两日收盘相同，支撑被确认。
42、铺垫：上涨中出现短暂整理，随后继续走高。
43、十字晨星：晨星组合中的十字版，常见底部信号。
44、晨星：阴线 + 小实体 + 阳线，确认反弹。
45、颈上线：下跌途中小幅反弹未及上一日低点。
46、刺透形态：第二日阳线刺入前一日实体之上半部。
47、黄包车夫：长腿十字的变体，实体位于振幅中点。
48、上升/下降三法：长K + 三根小K + 再次长K，趋势延续。
49、分离线：第二日开盘价与前一日相同并收出秃线。
50、射击之星：高位带长上影的小实体，见顶信号。
51、短蜡烛：实体短小，多为空档期或休整。
52、纺锤：上下影较长的短实体，显示犹豫。
53、停顿形态：强势拉升后的小阳，提示趋势或将暂停。
54、条形三明治：阴阳阳组合，第三日收于第一日价格附近。
55、探水竿：极长下影的小实体，测试支撑。
56、跳空并列阴阳线：跳空后阳阴并列，趋势未改。
57、插入：下跌中出现高开回吐，往往延续原趋势。
58、三星：连续三根十字，重大变盘信号。
59、奇特三河床：三根K线构筑底部平台。
60、向上跳空的两只乌鸦：两根跳空阴线压制上行。
61、向下跳空的两只乌鸦：熊市中连续跳空阴线，延续跌势。`;
</script>

<style scoped>
.introduction-view {
  display: flex;
  flex-direction: column;
  gap: var(--gap-lg);
  padding: var(--gap-md);
  max-width: 1400px;
  margin: 0 auto;
}

/* Hero 区域优化 */
.hero-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
  color: #fff;
  border: none;
  box-shadow: 0 10px 40px rgba(102, 126, 234, 0.3);
  overflow: hidden;
  position: relative;
}

.hero-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: radial-gradient(circle at 20% 50%, rgba(255, 255, 255, 0.1) 0%, transparent 50%);
  pointer-events: none;
}

.hero-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--gap-lg);
  flex-wrap: wrap;
  position: relative;
  z-index: 1;
}

.hero-content > div:first-child {
  flex: 1;
  min-width: 300px;
}

.hero-tagline {
  letter-spacing: 0.15em;
  text-transform: uppercase;
  font-size: var(--font-size-sm);
  font-weight: 600;
  opacity: 0.95;
  margin-bottom: var(--gap-sm);
  display: inline-block;
  padding: 4px 12px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 20px;
  backdrop-filter: blur(10px);
  text-align: left;
}

.hero-tagline h2{
  text-align: left;
}

.hero-content h2 {
  font-size: 2rem;
  font-weight: 700;
  margin: var(--gap-md) 0;
  line-height: 1.3;
  text-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.hero-desc {
  opacity: 0.95;
  line-height: 1.8;
  font-size: var(--font-size-md);
  margin-bottom: var(--gap-lg);
  max-width: 600px;
  text-align: left;
}

.hero-badges {
  display: flex;
  gap: var(--gap-md);
  flex-wrap: wrap;
  align-items: center;
}

.hero-badge {
  background: rgba(255, 255, 255, 0.2);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 16px;
  padding: 16px 20px;
  min-width: 110px;
  text-align: center;
  transition: all 0.3s ease;
}

.hero-badge:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.hero-badge .value {
  font-size: 1.75rem;
  font-weight: 700;
  margin-bottom: 4px;
}

.hero-badge .label {
  font-size: var(--font-size-sm);
  opacity: 0.9;
}

/* 卡片样式统一优化 */
.intro-section,
.indicator-card,
.kline-card {
  border-radius: 16px;
  transition: all 0.3s ease;
  border: 1px solid rgba(0, 0, 0, 0.05);
}

.intro-section:hover,
.indicator-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
  font-size: var(--font-size-lg);
  color: var(--color-text);
}

.section-header i {
  font-size: 1.2em;
  color: var(--color-primary);
}

.intro-section p {
  line-height: 1.8;
  color: var(--color-text);
  margin-bottom: var(--gap-md);
  font-size: var(--font-size-md);
}

.intro-section :deep(.el-tag) {
  margin-top: var(--gap-sm);
  font-size: var(--font-size-sm);
}

/* 规则列表优化 */
.rule-list {
  padding-left: 20px;
  margin: 0;
}

.rule-list li {
  line-height: 2;
  color: var(--color-text);
  font-size: var(--font-size-md);
  margin-bottom: 8px;
}

.rule-list li::marker {
  color: var(--color-primary);
}

/* K 线形态卡片优化 */
.kline-card {
  margin-top: var(--gap-lg);
}

.kline-card :deep(.el-card__header) {
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  padding: var(--gap-md) var(--gap-lg);
}

.kline-card :deep(.el-card__body) {
  padding: var(--gap-lg);
}

.kline-content {
  margin-top: var(--gap-md);
  background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
  color: #e2e8f0;
  border-radius: 12px;
  padding: var(--gap-lg);
  overflow: auto;
  font-family: 'JetBrains Mono', 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: var(--font-size-sm);
  line-height: 1.8;
  white-space: pre-wrap;
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: inset 0 2px 8px rgba(0, 0, 0, 0.3);
  max-height: 600px;
}

.kline-content::-webkit-scrollbar {
  width: 8px;
}

.kline-content::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.05);
  border-radius: 4px;
}

.kline-content::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.2);
  border-radius: 4px;
}

.kline-content::-webkit-scrollbar-thumb:hover {
  background: rgba(255, 255, 255, 0.3);
}

/* 指标标签优化 */
.indicator-card :deep(.el-tag) {
  margin: 4px;
  font-size: var(--font-size-sm);
  padding: 6px 12px;
  border-radius: 6px;
}

/* 折叠面板优化 */
.indicator-card :deep(.el-collapse) {
  border: none;
}

.indicator-card :deep(.el-collapse-item__header) {
  font-size: var(--font-size-md);
  font-weight: 500;
  padding: var(--gap-md);
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
}

.indicator-card :deep(.el-collapse-item__content) {
  padding: var(--gap-md);
  padding-top: var(--gap-sm);
}

/* 按钮优化 */
.hero-content :deep(.el-button) {
  font-size: var(--font-size-md);
  padding: 10px 20px;
  border-radius: 24px;
  font-weight: 500;
  transition: all 0.3s ease;
}

.hero-content :deep(.el-button--primary) {
  background: rgba(255, 255, 255, 0.25);
  border-color: rgba(255, 255, 255, 0.4);
  color: #fff;
  backdrop-filter: blur(10px);
}

.hero-content :deep(.el-button--primary:hover) {
  background: rgba(255, 255, 255, 0.35);
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}

.hero-content :deep(.el-button:not(.el-button--primary)) {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.3);
  color: #fff;
  backdrop-filter: blur(10px);
}

.hero-content :deep(.el-button:not(.el-button--primary):hover) {
  background: rgba(255, 255, 255, 0.25);
  transform: translateY(-2px);
}

/* 响应式设计 */
@media (max-width: 768px) {
  .introduction-view {
    padding: var(--gap-sm);
    gap: var(--gap-md);
  }

  .hero-content {
    flex-direction: column;
    text-align: center;
  }

  .hero-content h2 {
    font-size: 1.5rem;
  }

  .hero-badges {
    justify-content: center;
    width: 100%;
  }

  .hero-badge {
    flex: 1;
    min-width: 100px;
  }

  .section-header {
    font-size: var(--font-size-md);
  }

  .kline-content {
    font-size: 11px;
    max-height: 400px;
    padding: var(--gap-md);
  }
}

@media (max-width: 480px) {
  .hero-content h2 {
    font-size: 1.25rem;
  }

  .hero-badge .value {
    font-size: 1.5rem;
  }

  .kline-content {
    font-size: 10px;
    line-height: 1.6;
  }
}

/* 动画效果 */
@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.intro-section,
.indicator-card,
.kline-card {
  animation: fadeInUp 0.5s ease-out;
}

.intro-section:nth-child(1) { animation-delay: 0.1s; }
.intro-section:nth-child(2) { animation-delay: 0.2s; }
.intro-section:nth-child(3) { animation-delay: 0.3s; }
.intro-section:nth-child(4) { animation-delay: 0.4s; }
</style>


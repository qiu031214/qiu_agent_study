<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { message } from "ant-design-vue";

import AmapTripMap from "../components/AmapTripMap.vue";
import {
  editTrip,
  fetchWeatherForecast,
  getMarkdownExportUrl,
  getPdfExportUrl,
  poiSearch,
  replaceSpot,
  saveTrip,
} from "../services/api";
import { useItineraryStore } from "../stores/itinerary";
import type { Itinerary, PoiCandidate, WeatherForecastResponse } from "../types";

const router = useRouter();
const { itinerary, setItinerary } = useItineraryStore();

const saving = ref(false);
const exportingPdf = ref(false);
const exportingMarkdown = ref(false);
const editing = ref(false);
const editScope = ref("day_1");
const editInstruction = ref("这一天节奏更轻松一点，减少固定安排。");
const weatherLoading = ref(false);
const weatherError = ref("");
const weather = ref<WeatherForecastResponse | null>(null);

// ---- 景点替换相关状态 ----
const spotPickerVisible = ref(false);
const spotPickerDayIndex = ref(0);
const spotPickerSpotName = ref("");
const spotSearchKeyword = ref("");
const spotSearchResults = ref<PoiCandidate[]>([]);
const spotSearchLoading = ref(false);
const spotSearchPerformed = ref(false);
const spotReplacing = ref(false);

function formatShortDate(dateText?: string | null): string {
  if (!dateText) return "待定";
  const parts = dateText.split("-");
  if (parts.length !== 3) return dateText;
  return `${parts[1]}-${parts[2]}`;
}

function formatWeatherDate(dateText?: string | null, week?: string | null): string {
  const weekdayMap: Record<string, string> = {
    "1": "周一", "2": "周二", "3": "周三", "4": "周四",
    "5": "周五", "6": "周六", "7": "周日",
  };
  const weekday = week ? weekdayMap[week] || `周${week}` : "";
  return [formatShortDate(dateText), weekday].filter(Boolean).join(" ");
}

const budgetItems = computed(() => {
  if (!itinerary.value) return [];
  const budget = itinerary.value.budget_breakdown;
  return [
    { label: "景点门票", value: `¥${budget.tickets.toFixed(0)}` },
    { label: "酒店住宿", value: `¥${budget.hotel.toFixed(0)}` },
    { label: "餐饮费用", value: `¥${budget.meals.toFixed(0)}` },
    { label: "交通费用", value: `¥${budget.transport.toFixed(0)}` },
  ];
});

const dayBudgetItems = computed(() => {
  if (!itinerary.value) return [];
  return itinerary.value.days.map((day) => {
    const tickets = day.spots.reduce((sum, spot) => sum + (spot.estimated_cost ?? 0), 0);
    const meals = day.meals.reduce((sum, meal) => sum + (meal.estimated_cost ?? 0), 0);
    const transport = day.transport.reduce((sum, item) => sum + (item.estimated_cost ?? 0), 0);
    const hotel = day.hotel?.estimated_cost ?? 0;
    return {
      key: day.day_index,
      title: `第${day.day_index}天`,
      subtitle: day.theme || "未命名主题",
      tickets, meals, transport, hotel,
      total: tickets + meals + transport + hotel,
    };
  });
});

const mapPoints = computed(() => {
  if (!itinerary.value) return [];
  return itinerary.value.days.flatMap((day) =>
    day.spots.map((spot) => ({
      key: `${day.day_index}-${spot.name}`,
      dayIndex: day.day_index,
      date: day.date || "待定",
      theme: day.theme || "未命名主题",
      name: spot.name,
      address: spot.address || spot.location || "待补充",
      latitude: spot.latitude,
      longitude: spot.longitude,
      poiId: spot.poi_id,
      imageUrl: spot.image_url,
      description: spot.description || "暂无说明",
    }))
  );
});

const technicalTipKeywords = ["LLM", "RAG", "LangChain", "Chroma", "演示", "测试", "规则", "模型", "源码"];
const rainWeatherKeywords = ["雨", "阵雨", "雷阵雨", "小雨", "中雨", "大雨"];
const sunnyTipKeywords = ["防晒", "太阳", "日照", "晒"];

const weatherText = computed(() => {
  if (!weather.value) return "";
  return weather.value.days.map((day) => `${day.day_weather || ""}${day.night_weather || ""}`).join(" ");
});

const hasRainyWeather = computed(() =>
  rainWeatherKeywords.some((keyword) => weatherText.value.includes(keyword))
);

const displayTips = computed(() => {
  if (!itinerary.value) return [];
  const tips = itinerary.value.tips
    .map((tip) => tip.trim())
    .filter(Boolean)
    .filter((tip) => !technicalTipKeywords.some((keyword) => tip.includes(keyword)));
  const weatherAwareTips = hasRainyWeather.value
    ? tips.filter((tip) => !sunnyTipKeywords.some((keyword) => tip.includes(keyword)))
    : tips;
  if (hasRainyWeather.value) {
    weatherAwareTips.push("天气可能有雨，建议随身带伞或轻便雨衣。");
    weatherAwareTips.push("阴雨天路面湿滑，洱海边和古镇石板路建议穿防滑鞋。");
  }
  const uniqueTips = Array.from(new Set(weatherAwareTips));
  if (uniqueTips.length) return uniqueTips;
  return [
    `建议根据${itinerary.value.destination}当天实时天气准备雨具或薄外套。`,
    "古镇、生态廊道和石板路更适合慢慢走，鞋子尽量选择舒适防滑的款式。",
  ];
});

function buildVisibleItinerary(): Itinerary | null {
  if (!itinerary.value) return null;
  return { ...itinerary.value, tips: displayTips.value };
}

async function loadWeather() {
  if (!itinerary.value?.destination) { weather.value = null; return; }
  weatherLoading.value = true;
  weatherError.value = "";
  try {
    weather.value = await fetchWeatherForecast(itinerary.value.destination);
  } catch (error) {
    console.error(error);
    weather.value = null;
    weatherError.value = "天气信息加载失败。";
  } finally {
    weatherLoading.value = false;
  }
}

watch(() => itinerary.value?.destination, () => { void loadWeather(); }, { immediate: true });
watch(() => itinerary.value?.trip_id, () => {
  const firstDay = itinerary.value?.days[0];
  editScope.value = firstDay ? `day_${firstDay.day_index}` : "day_1";
}, { immediate: true });

async function openPdfExport() {
  const toExport = buildVisibleItinerary();
  if (!toExport) return;
  const w = window.open("about:blank", "_blank");
  exportingPdf.value = true;
  try {
    await saveTrip(toExport);
    if (w) w.location.href = getPdfExportUrl(toExport.trip_id);
    else window.location.href = getPdfExportUrl(toExport.trip_id);
  } catch { w?.close(); message.error("导出 PDF 前同步当前行程失败。"); }
  finally { exportingPdf.value = false; }
}

async function openMarkdownExport() {
  const toExport = buildVisibleItinerary();
  if (!toExport) return;
  const w = window.open("about:blank", "_blank");
  exportingMarkdown.value = true;
  try {
    await saveTrip(toExport);
    if (w) w.location.href = getMarkdownExportUrl(toExport.trip_id);
    else window.location.href = getMarkdownExportUrl(toExport.trip_id);
  } catch { w?.close(); message.error("导出 Markdown 前同步当前行程失败。"); }
  finally { exportingMarkdown.value = false; }
}

async function handleSave() {
  const toSave = buildVisibleItinerary();
  if (!toSave) return;
  saving.value = true;
  try {
    await saveTrip(toSave);
    message.success("行程已保存，可以去历史列表查看。");
  } catch { message.error("保存行程失败。"); }
  finally { saving.value = false; }
}

const sectionIds = [
  "section-overview", "section-budget", "section-day-budget",
  "section-edit", "section-map", "section-weather", "section-points", "section-daily",
];

function scrollToSection(index: number) {
  const id = sectionIds[index];
  if (!id) return;
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function handleEdit() {
  if (!itinerary.value) return;
  const instruction = editInstruction.value.trim();
  if (!instruction) { message.warning("请先输入想如何调整行程。"); return; }
  editing.value = true;
  try {
    const updated = await editTrip({
      trip_id: itinerary.value.trip_id,
      current_itinerary: itinerary.value,
      user_instruction: instruction,
      edit_scope: editScope.value,
      preserve_constraints: ["保留预算结构", "保留目的地和旅行日期"],
    });
    setItinerary(updated);
    message.success("行程已智能调整。");
  } catch { message.error("智能调整失败，请稍后再试。"); }
  finally { editing.value = false; }
}

// ---- 景点替换：打开搜索弹窗 ----
function openSpotPicker(dayIndex: number, spotName: string) {
  spotPickerDayIndex.value = dayIndex;
  spotPickerSpotName.value = spotName;
  spotSearchKeyword.value = spotName;
  spotSearchResults.value = [];
  spotSearchPerformed.value = false;
  spotPickerVisible.value = true;
}

// ---- 景点替换：搜索附近POI ----
async function searchSpotCandidates() {
  const keyword = spotSearchKeyword.value.trim();
  if (!keyword || !itinerary.value) return;
  spotSearchLoading.value = true;
  try {
    const results = await poiSearch(keyword, itinerary.value.destination);
    spotSearchResults.value = results;
    spotSearchPerformed.value = true;
  } catch { message.error("搜索景点失败。"); }
  finally { spotSearchLoading.value = false; }
}

// ---- 景点替换：确认替换 ----
async function confirmReplaceSpot(candidate: PoiCandidate) {
  if (!itinerary.value) return;
  if (candidate.latitude == null || candidate.longitude == null) {
    message.warning("该景点缺少坐标信息，请选择其他景点。");
    return;
  }
  spotReplacing.value = true;
  try {
    const updated = await replaceSpot({
      trip_id: itinerary.value.trip_id,
      current_itinerary: itinerary.value,
      day_index: spotPickerDayIndex.value,
      old_spot_name: spotPickerSpotName.value,
      new_spot: {
        name: candidate.name,
        address: candidate.address || "",
        latitude: candidate.latitude,
        longitude: candidate.longitude,
        poi_id: candidate.poi_id,
        image_url: candidate.image_url,
        description: `替换为：${candidate.name}`,
      },
    });
    setItinerary(updated);
    spotPickerVisible.value = false;
    message.success("景点已替换，预算已自动更新。");
  } catch { message.error("替换景点失败。"); }
  finally { spotReplacing.value = false; }
}
</script>

<template>
  <section v-if="itinerary" class="result-page">
    <!-- ===== 侧边栏 ===== -->
    <aside class="sidebar-card">
      <div class="sidebar-card__title">行程导航</div>
      <ul class="sidebar-list">
        <li
          v-for="(label, index) in ['行程概览','预算明细','按天花费','智能调整','景点地图','天气信息','点位明细','每日行程']"
          :key="label"
          class="sidebar-list__item"
          @click="scrollToSection(index)"
        >{{ label }}</li>
      </ul>

      <div class="sidebar-actions">
        <button class="back-button" @click="router.push('/')">返回规划页</button>
        <button class="save-button" :disabled="saving" @click="handleSave">
          {{ saving ? "保存中..." : "保存行程" }}
        </button>
        <button class="history-button" @click="router.push('/history')">历史列表</button>
        <button class="export-button" :disabled="exportingPdf" @click="openPdfExport">
          {{ exportingPdf ? "准备 PDF..." : "导出 PDF" }}
        </button>
        <button class="export-button export-button--light" :disabled="exportingMarkdown" @click="openMarkdownExport">
          {{ exportingMarkdown ? "准备中..." : "导出 Markdown" }}
        </button>
      </div>
    </aside>

    <!-- ===== 主体内容 ===== -->
    <div class="result-grid">
      <!-- 行程概览 -->
      <section id="section-overview" class="result-card">
        <div class="result-card__title">{{ itinerary.destination }}旅行计划</div>
        <div class="info-row"><strong>行程 ID：</strong>{{ itinerary.trip_id }}</div>
        <div class="info-row">
          <strong>日期：</strong>
          {{ itinerary.days[0]?.date || "待定" }} 至 {{ itinerary.days[itinerary.days.length - 1]?.date || "待定" }}
        </div>
        <div class="info-row"><strong>地点：</strong>{{ itinerary.destination }}</div>
        <div class="info-row summary-text">{{ itinerary.summary }}</div>
        <div v-if="displayTips.length" class="overview-tips">
          <div class="overview-tips__title">旅行提示</div>
          <ul><li v-for="tip in displayTips" :key="tip">{{ tip }}</li></ul>
        </div>
      </section>

      <!-- 预算明细 -->
      <section id="section-budget" class="result-card">
        <div class="result-card__title">预算明细</div>
        <div class="budget-grid">
          <div v-for="item in budgetItems" :key="item.label" class="budget-box">
            <div class="budget-box__label">{{ item.label }}</div>
            <div class="budget-box__value">{{ item.value }}</div>
          </div>
        </div>
        <div class="budget-total">
          <span>预估总费用</span>
          <strong>¥{{ itinerary.estimated_budget.toFixed(0) }}</strong>
        </div>
      </section>

      <!-- 景点地图 -->
      <section id="section-map" class="result-card result-card--map">
        <div class="result-card__title">景点地图</div>
        <AmapTripMap :points="mapPoints" />
      </section>

      <!-- 天气 -->
      <section id="section-weather" class="result-card result-card--weather">
        <div class="result-card__title">天气信息</div>
        <div v-if="weatherLoading" class="weather-state">正在加载天气信息...</div>
        <div v-else-if="weatherError" class="weather-state">{{ weatherError }}</div>
        <div v-else-if="weather" class="weather-grid">
          <article v-for="day in weather.days" :key="`${day.date}-${day.week}`" class="weather-card">
            <div class="weather-card__date">{{ formatWeatherDate(day.date, day.week) }}</div>
            <div class="weather-card__temp">{{ day.day_temp || "-" }}° / {{ day.night_temp || "-" }}°</div>
            <div class="weather-card__desc">白天：{{ day.day_weather || "未知" }}</div>
            <div class="weather-card__desc">夜间：{{ day.night_weather || "未知" }}</div>
          </article>
        </div>
        <div v-else class="weather-state">暂无天气信息。</div>
      </section>

      <!-- 智能调整 -->
      <section id="section-edit" class="result-card result-card--full">
        <div class="result-card__title">智能调整行程</div>
        <div class="edit-panel">
          <div class="edit-panel__controls">
            <label class="edit-field">
              <span>调整范围</span>
              <select v-model="editScope">
                <option v-for="day in itinerary.days" :key="day.day_index" :value="`day_${day.day_index}`">
                  第{{ day.day_index }}天 · {{ day.theme || "未命名主题" }}
                </option>
              </select>
            </label>
            <button class="edit-submit-button" :disabled="editing" @click="handleEdit">
              {{ editing ? "调整中..." : "智能调整" }}
            </button>
          </div>
          <textarea v-model="editInstruction" class="edit-textarea" rows="3"
            placeholder="例如：第二天轻松一点，不要安排太满；第三天想换成适合看日落的地点。"></textarea>
        </div>
      </section>

      <!-- 按天花费 -->
      <section id="section-day-budget" class="result-card result-card--full">
        <div class="result-card__title">按天花费</div>
        <div class="day-budget-grid">
          <article v-for="item in dayBudgetItems" :key="item.key" class="day-budget-card">
            <div class="day-budget-card__header">
              <span>{{ item.title }}</span><span>{{ item.subtitle }}</span>
            </div>
            <div class="day-budget-card__body">
              <div class="day-budget-row"><span>门票</span><strong>¥{{ item.tickets.toFixed(0) }}</strong></div>
              <div class="day-budget-row"><span>餐饮</span><strong>¥{{ item.meals.toFixed(0) }}</strong></div>
              <div class="day-budget-row"><span>交通</span><strong>¥{{ item.transport.toFixed(0) }}</strong></div>
              <div class="day-budget-row"><span>住宿</span><strong>¥{{ item.hotel.toFixed(0) }}</strong></div>
              <div class="day-budget-row day-budget-row--total"><span>当日合计</span><strong>¥{{ item.total.toFixed(0) }}</strong></div>
            </div>
          </article>
        </div>
      </section>

      <!-- 地图点位明细（含替换按钮） -->
      <section id="section-points" class="result-card result-card--full">
        <div class="result-card__title">地图点位明细</div>
        <div class="point-grid">
          <article v-for="point in mapPoints" :key="point.key" class="point-card">
            <div class="point-card__header">
              <span>第{{ point.dayIndex }}天 · {{ point.name }}</span>
              <span>{{ formatShortDate(point.date) }}</span>
            </div>
            <div class="point-card__body">
              <div
                v-if="point.imageUrl"
                class="point-card__image"
                :style="{ backgroundImage: `url(${point.imageUrl})` }"
              ></div>
              <div v-else class="point-card__image point-card__image--empty">暂无景点图片</div>
              <div class="point-card__line"><strong>主题：</strong><span>{{ point.theme }}</span></div>
              <div class="point-card__line"><strong>地址：</strong><span>{{ point.address }}</span></div>
              <div class="point-card__desc">{{ point.description }}</div>
              <button class="replace-spot-btn" @click="openSpotPicker(point.dayIndex, point.name)">🔄 换一个景点</button>
            </div>
          </article>
        </div>
      </section>

      <!-- 每日行程（含替换按钮） -->
      <section id="section-daily" class="result-card result-card--full">
        <div class="result-card__title">每日行程</div>
        <div class="day-list">
          <details v-for="day in itinerary.days" :key="day.day_index" class="day-card" :open="day.day_index === 1">
            <summary class="day-card__header">
              <span>第{{ day.day_index }}天 · {{ day.theme || "未命名主题" }}</span>
              <span class="day-card__meta">{{ formatShortDate(day.date) }}</span>
            </summary>
            <div class="day-card__body">
              <div class="day-card__section">
                <strong>主要景点：</strong><span>{{ day.spots[0]?.name || "未安排" }}</span>
                <button v-if="day.spots[0]" class="inline-replace-btn"
                  @click.stop="openSpotPicker(day.day_index, day.spots[0].name)">替换</button>
              </div>
              <div class="day-card__section"><strong>景点地址：</strong><span>{{ day.spots[0]?.address || day.spots[0]?.location || "待补充" }}</span></div>
              <div class="day-card__section"><strong>餐饮建议：</strong><span>{{ day.meals[0]?.name || "未安排" }}</span></div>
              <div class="day-card__section"><strong>住宿安排：</strong><span>{{ day.hotel?.name || "未安排" }}</span></div>
              <div class="day-card__section">
                <strong>交通信息：</strong>
                <span>
                  {{ day.transport[0]?.distance_km != null
                    ? `${day.transport[0].distance_km.toFixed(2)} km / ${day.transport[0].estimated_minutes ?? 0} 分钟`
                    : day.transport[0]?.duration || "待补充" }}
                </span>
              </div>
              <div class="day-card__section"><strong>备注：</strong><span>{{ day.notes[day.notes.length - 1] || "无" }}</span></div>
            </div>
          </details>
        </div>
      </section>
    </div>

    <!-- ===== 景点替换弹窗 ===== -->
    <div v-if="spotPickerVisible" class="modal-overlay" @click.self="spotPickerVisible = false">
      <div class="modal-card">
        <div class="modal-card__title">替换景点 — 第{{ spotPickerDayIndex }}天 "{{ spotPickerSpotName }}"</div>

        <div class="modal-search">
          <input
            v-model="spotSearchKeyword"
            class="modal-search__input"
            placeholder="输入景点名称搜索..."
            @keyup.enter="searchSpotCandidates"
          />
          <button class="modal-search__btn" :disabled="spotSearchLoading" @click="searchSpotCandidates">
            {{ spotSearchLoading ? "搜索中..." : "搜索" }}
          </button>
        </div>

        <div v-if="spotSearchResults.length" class="modal-results">
          <article
            v-for="candidate in spotSearchResults"
            :key="candidate.poi_id || candidate.name"
            class="candidate-card"
            @click="confirmReplaceSpot(candidate)"
          >
            <div
              v-if="candidate.image_url"
              class="candidate-card__image"
              :style="{ backgroundImage: `url(${candidate.image_url})` }"
            ></div>
            <div v-else class="candidate-card__image candidate-card__image--empty">暂无图片</div>
            <div class="candidate-card__info">
              <strong>{{ candidate.name }}</strong>
              <span v-if="candidate.address" class="candidate-card__addr">{{ candidate.address }}</span>
              <span v-if="candidate.distance_km != null" class="candidate-card__dist">
                距市中心约 {{ candidate.distance_km.toFixed(1) }} km
              </span>
            </div>
            <button class="candidate-card__pick" :disabled="spotReplacing">
              {{ spotReplacing ? "替换中..." : "选这个" }}
            </button>
          </article>
        </div>

        <div v-else-if="spotSearchLoading" class="modal-state">搜索中，请稍候...</div>
        <div v-else-if="!spotSearchPerformed" class="modal-state">
          输入关键词后点击"搜索"查找景点。
        </div>
        <div v-else-if="spotSearchKeyword && spotSearchPerformed" class="modal-state">
          没有找到匹配的景点，换个关键词试试。
        </div>

        <button class="modal-close" @click="spotPickerVisible = false">取消</button>
      </div>
    </div>
  </section>

  <!-- 无数据状态 -->
  <section v-else class="empty-state">
    <div class="empty-state__card">
      <h2>还没有生成结果</h2>
      <p>先回到规划页生成一条 itinerary，结果页就会开始展示真实数据。</p>
      <button class="back-button" @click="router.push('/')">返回规划页</button>
    </div>
  </section>
</template>

<style scoped>
/* ===== 原有样式 ===== */
.result-page { display: grid; grid-template-columns: 200px 1fr; gap: 22px; }
.sidebar-card, .result-card, .empty-state__card {
  border-radius: 24px; background: rgba(255,255,255,.92);
  box-shadow: 0 22px 55px rgba(98,116,164,.12); backdrop-filter: blur(14px);
}
.sidebar-card { align-self: start; padding: 18px; }
.sidebar-card__title, .result-card__title {
  margin-bottom: 14px; padding: 12px 14px; border-radius: 14px;
  background: linear-gradient(135deg, #6d82de 0%, #8a67cf 100%);
  color: #fff; font-size: 15px; font-weight: 700;
}
.sidebar-list { display: grid; gap: 12px; padding: 0; margin: 0 0 18px; list-style: none; color: #475467; font-size: 14px; }
.sidebar-list__item { cursor: pointer; transition: color .15s, padding-left .15s; }
.sidebar-list__item:hover { color: #5d66c3; padding-left: 4px; }
.sidebar-actions { display: grid; gap: 10px; }
.back-button, .save-button, .history-button, .export-button {
  width: 100%; border: none; border-radius: 14px; padding: 12px 16px; font-size: 14px; font-weight: 700; cursor: pointer;
}
.back-button { background: rgba(109,130,222,.12); color: #5d66c3; }
.save-button { background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%); color: #fff; }
.save-button:disabled, .export-button:disabled { opacity: .7; cursor: wait; }
.history-button { background: rgba(79,70,229,.1); color: #5b5bd6; }
.export-button { background: rgba(59,130,246,.12); color: #3568d4; }
.export-button--light { background: rgba(16,185,129,.12); color: #0f8c63; }
.result-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.result-card { padding: 18px; }
.result-card--map, .result-card--weather { min-height: 330px; }
.result-card--full { grid-column: 1 / -1; }
.info-row { margin-bottom: 10px; color: #475467; line-height: 1.7; }
.summary-text { margin-top: 14px; }
.overview-tips { margin-top: 18px; padding: 14px 16px; border-radius: 16px; background: linear-gradient(135deg, rgba(109,130,222,.08), rgba(138,103,207,.08)); border: 1px solid rgba(98,116,164,.08); }
.overview-tips__title { margin-bottom: 8px; color: #465467; font-weight: 800; }
.overview-tips ul { display: grid; gap: 8px; margin: 0; padding-left: 18px; color: #5d6675; line-height: 1.7; }
.budget-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
.budget-box { padding: 16px; border-radius: 16px; background: #f8faff; border: 1px solid rgba(98,116,164,.08); }
.budget-box__label { color: #667085; font-size: 13px; }
.budget-box__value { margin-top: 10px; color: #3b82f6; font-size: 22px; font-weight: 700; }
.budget-total { display: flex; justify-content: space-between; align-items: center; margin-top: 14px; padding: 16px 18px; border-radius: 18px; background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%); color: #fff; }
.budget-total strong { font-size: 28px; }
.weather-state { color: #667085; line-height: 1.8; }
.weather-grid { display: grid; gap: 12px; }
.weather-card { padding: 14px; border-radius: 16px; background: #f8faff; border: 1px solid rgba(98,116,164,.08); }
.weather-card__date { color: #465467; font-weight: 700; }
.weather-card__temp { margin: 8px 0; color: #3b82f6; font-size: 24px; font-weight: 800; }
.weather-card__desc { color: #667085; line-height: 1.7; }
.edit-panel { display: grid; gap: 14px; }
.edit-panel__controls { display: grid; grid-template-columns: minmax(0, 1fr) 150px; gap: 12px; align-items: end; }
.edit-field { display: grid; gap: 8px; color: #465467; font-weight: 700; }
.edit-field select, .edit-textarea { width: 100%; border: 1px solid rgba(98,116,164,.18); border-radius: 14px; background: #fbfcff; color: #334155; font: inherit; outline: none; }
.edit-field select { min-height: 44px; padding: 0 14px; }
.edit-textarea { resize: vertical; min-height: 92px; padding: 12px 14px; line-height: 1.7; }
.edit-field select:focus, .edit-textarea:focus { border-color: rgba(109,130,222,.65); box-shadow: 0 0 0 3px rgba(109,130,222,.12); }
.edit-submit-button { min-height: 44px; border: none; border-radius: 14px; background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%); color: #fff; font-weight: 800; cursor: pointer; }
.edit-submit-button:disabled { opacity: .7; cursor: wait; }
.day-budget-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
.day-budget-card { border-radius: 18px; overflow: hidden; border: 1px solid rgba(98,116,164,.08); background: #fbfcff; }
.day-budget-card__header { display: flex; justify-content: space-between; gap: 12px; padding: 14px 16px; background: rgba(109,130,222,.08); color: #465467; font-weight: 700; }
.day-budget-card__body { display: grid; gap: 10px; padding: 16px; }
.day-budget-row { display: flex; justify-content: space-between; gap: 12px; color: #475467; }
.day-budget-row--total { padding-top: 10px; border-top: 1px solid rgba(98,116,164,.08); color: #2f4fa5; }
.point-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 14px; }
.point-card { border-radius: 18px; overflow: hidden; border: 1px solid rgba(98,116,164,.08); background: #fbfcff; }
.point-card__header { display: flex; justify-content: space-between; gap: 12px; padding: 14px 16px; background: rgba(109,130,222,.08); color: #465467; font-weight: 700; }
.point-card__body { display: grid; gap: 10px; padding: 16px; }
.point-card__image { min-height: 150px; border-radius: 14px; background-position: center; background-size: cover; background-color: #eef3ff; }
.point-card__image--empty { display: grid; place-items: center; color: #7b8494; font-weight: 700; background: linear-gradient(135deg, rgba(129,179,255,.18), rgba(137,108,230,.15)), #f7f9ff; }
.point-card__line { color: #475467; line-height: 1.7; }
.point-card__desc { padding-top: 10px; border-top: 1px solid rgba(98,116,164,.08); color: #667085; line-height: 1.7; }
.day-list { display: grid; gap: 12px; }
.day-card { border-radius: 18px; border: 1px solid rgba(98,116,164,.08); background: #fbfcff; overflow: hidden; }
.day-card__header { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 14px 16px; background: rgba(109,130,222,.08); color: #465467; font-weight: 700; cursor: pointer; list-style: none; }
.day-card__header::-webkit-details-marker { display: none; }
.day-card__header::after { content: "展开"; flex: 0 0 auto; padding: 4px 10px; border-radius: 999px; background: rgba(109,130,222,.12); color: #5b5bd6; font-size: 12px; }
.day-card[open] .day-card__header::after { content: "收起"; }
.day-card__meta { margin-left: auto; color: #667085; font-size: 13px; }
.day-card__body { display: grid; gap: 10px; padding: 16px; }
.day-card__section { color: #475467; line-height: 1.7; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.empty-state { display: grid; place-items: center; min-height: 360px; }
.empty-state__card { max-width: 560px; padding: 36px; text-align: center; }
.empty-state__card h2 { margin: 0 0 12px; }
.empty-state__card p { margin: 0 0 18px; color: #667085; line-height: 1.7; }

/* ===== 景点替换按钮 ===== */
.replace-spot-btn {
  margin-top: 8px;
  border: 1px solid rgba(109,130,222,.25);
  border-radius: 10px;
  padding: 8px 14px;
  background: rgba(109,130,222,.06);
  color: #5d66c3;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background .15s;
}
.replace-spot-btn:hover { background: rgba(109,130,222,.15); }

.inline-replace-btn {
  border: none;
  border-radius: 8px;
  padding: 4px 12px;
  background: rgba(109,130,222,.1);
  color: #5d66c3;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.inline-replace-btn:hover { background: rgba(109,130,222,.2); }

/* ===== 模态弹窗 ===== */
.modal-overlay {
  position: fixed; inset: 0; z-index: 100;
  background: rgba(0,0,0,.35);
  display: grid; place-items: center;
}
.modal-card {
  width: min(600px, 94vw); max-height: 85vh; overflow-y: auto;
  padding: 28px; border-radius: 28px;
  background: rgba(255,255,255,.97);
  box-shadow: 0 32px 80px rgba(0,0,0,.2);
}
.modal-card__title { margin-bottom: 18px; color: #31456a; font-size: 18px; font-weight: 800; }
.modal-search { display: flex; gap: 10px; margin-bottom: 18px; }
.modal-search__input {
  flex: 1; border: 1px solid rgba(98,116,164,.18); border-radius: 14px;
  padding: 12px 16px; font: inherit; outline: none;
}
.modal-search__input:focus { border-color: rgba(109,130,222,.5); box-shadow: 0 0 0 3px rgba(109,130,222,.1); }
.modal-search__btn {
  border: none; border-radius: 14px; padding: 0 20px;
  background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%);
  color: #fff; font-weight: 700; cursor: pointer;
}
.modal-search__btn:disabled { opacity: .7; }
.modal-results { display: grid; gap: 10px; margin-bottom: 16px; }
.candidate-card {
  display: grid; grid-template-columns: 80px 1fr auto; gap: 14px; align-items: center;
  padding: 12px; border-radius: 16px; border: 1px solid rgba(98,116,164,.08);
  background: #fbfcff; cursor: pointer; transition: background .15s;
}
.candidate-card:hover { background: rgba(109,130,222,.06); }
.candidate-card__image {
  width: 80px; height: 60px; border-radius: 10px;
  background-position: center; background-size: cover; background-color: #eef3ff;
}
.candidate-card__image--empty {
  display: grid; place-items: center; color: #9ca3af; font-size: 12px;
}
.candidate-card__info { display: grid; gap: 4px; }
.candidate-card__addr, .candidate-card__dist { color: #6b7280; font-size: 12px; }
.candidate-card__pick {
  border: none; border-radius: 10px; padding: 8px 16px;
  background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%);
  color: #fff; font-size: 13px; font-weight: 700; cursor: pointer;
}
.candidate-card__pick:disabled { opacity: .7; }
.modal-state { padding: 28px; text-align: center; color: #667085; }
.modal-close {
  display: block; margin: 0 auto; border: none; border-radius: 12px;
  padding: 10px 24px; background: rgba(109,130,222,.08); color: #5d66c3;
  font-weight: 600; cursor: pointer;
}

@media (max-width: 960px) {
  .result-page { grid-template-columns: 1fr; }
  .result-grid { grid-template-columns: 1fr; }
  .edit-panel__controls { grid-template-columns: 1fr; }
  .candidate-card { grid-template-columns: 60px 1fr; }
  .candidate-card__pick { grid-column: 1 / -1; }
}
</style>

<script setup lang="ts">
import { message } from "ant-design-vue";
import { onMounted, ref } from "vue";

import { getTripStats } from "../services/api";
import type { TokenStatsResponse } from "../types";

const loading = ref(false);
const stats = ref<TokenStatsResponse | null>(null);

function formatTokens(n: number): string {
  if (n >= 10000) {
    return `${(n / 1000).toFixed(1)}k`;
  }
  return n.toLocaleString();
}

async function loadStats() {
  loading.value = true;
  try {
    stats.value = await getTripStats();
  } catch (error) {
    console.error(error);
    message.error("Token 统计加载失败。");
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  void loadStats();
});
</script>

<template>
  <section class="stats-page">
    <div class="stats-header">
      <div>
        <h2>Token 消耗统计</h2>
        <p>汇总所有已保存行程的 LLM 调用 token 消耗。</p>
      </div>
      <button class="refresh-button" @click="loadStats">刷新</button>
    </div>

    <div v-if="loading" class="stats-state">正在加载统计...</div>
    <div v-else-if="!stats || stats.trip_count === 0" class="stats-state">
      还没有已保存的行程，生成并保存一条行程后即可查看 token 消耗。
    </div>

    <div v-else class="stats-content">
      <!-- 汇总卡片 -->
      <div class="summary-grid">
        <div class="summary-card">
          <div class="summary-card__label">已统计行程数</div>
          <div class="summary-card__value">{{ stats.trip_count }}</div>
        </div>
        <div class="summary-card">
          <div class="summary-card__label">总输入 Token</div>
          <div class="summary-card__value summary-card__value--prompt">
            {{ formatTokens(stats.total_prompt_tokens) }}
          </div>
        </div>
        <div class="summary-card">
          <div class="summary-card__label">总输出 Token</div>
          <div class="summary-card__value summary-card__value--completion">
            {{ formatTokens(stats.total_completion_tokens) }}
          </div>
        </div>
        <div class="summary-card">
          <div class="summary-card__label">总消耗 Token</div>
          <div class="summary-card__value summary-card__value--total">
            {{ formatTokens(stats.total_tokens) }}
          </div>
        </div>
      </div>

      <!-- 各行程明细 -->
      <div class="detail-section">
        <div class="detail-section__title">各行程明细</div>
        <div class="detail-grid">
          <article
            v-for="item in stats.items"
            :key="item.trip_id"
            class="detail-card"
          >
            <div class="detail-card__header">
              <span class="detail-card__destination">{{ item.destination }}</span>
              <span class="detail-card__trip-id">{{ item.trip_id }}</span>
            </div>
            <div class="detail-card__rows">
              <div class="detail-row">
                <span>Query Rewrite</span>
                <span>
                  {{ item.token_usage.rewrite_prompt_tokens }} /
                  {{ item.token_usage.rewrite_completion_tokens }}
                </span>
              </div>
              <div class="detail-row">
                <span>Rerank</span>
                <span>
                  {{ item.token_usage.rerank_prompt_tokens }} /
                  {{ item.token_usage.rerank_completion_tokens }}
                </span>
              </div>
              <div class="detail-row">
                <span>Query Embedding</span>
                <span>
                  {{ item.token_usage.embedding_prompt_tokens }} /
                  {{ item.token_usage.embedding_completion_tokens }}
                </span>
              </div>
              <div class="detail-row">
                <span>Planner</span>
                <span>
                  {{ item.token_usage.planner_prompt_tokens }} /
                  {{ item.token_usage.planner_completion_tokens }}
                </span>
              </div>
              <div class="detail-row detail-row--total">
                <span>小计</span>
                <strong>
                  输入 {{ item.token_usage.total_prompt_tokens }} /
                  输出 {{ item.token_usage.total_completion_tokens }}
                </strong>
              </div>
              <div class="detail-row detail-row--sum">
                <span>合计</span>
                <strong>{{ formatTokens(item.token_usage.total_tokens) }}</strong>
              </div>
            </div>
          </article>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.stats-page {
  display: grid;
  gap: 18px;
}

.stats-header {
  display: flex;
  justify-content: space-between;
  align-items: end;
  gap: 16px;
  padding: 24px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
}

.stats-header h2 {
  margin: 0 0 8px;
  font-size: 28px;
  color: #31456a;
}

.stats-header p {
  margin: 0;
  color: #667085;
}

.refresh-button {
  border: none;
  border-radius: 14px;
  padding: 12px 16px;
  background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%);
  color: #ffffff;
  font-weight: 700;
  cursor: pointer;
}

.stats-state {
  padding: 28px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
  color: #667085;
  text-align: center;
}

.stats-content {
  display: grid;
  gap: 18px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 14px;
}

.summary-card {
  padding: 22px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
}

.summary-card__label {
  color: #667085;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 10px;
}

.summary-card__value {
  font-size: 34px;
  font-weight: 800;
  color: #42558d;
}

.summary-card__value--prompt {
  color: #3b82f6;
}

.summary-card__value--completion {
  color: #8b5cf6;
}

.summary-card__value--total {
  color: #ef4444;
}

.detail-section {
  padding: 22px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
}

.detail-section__title {
  margin-bottom: 16px;
  padding: 12px 14px;
  border-radius: 14px;
  background: linear-gradient(135deg, #6d82de 0%, #8a67cf 100%);
  color: #ffffff;
  font-size: 15px;
  font-weight: 700;
}

.detail-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 14px;
}

.detail-card {
  border-radius: 18px;
  overflow: hidden;
  border: 1px solid rgba(98, 116, 164, 0.08);
  background: #fbfcff;
}

.detail-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  background: rgba(109, 130, 222, 0.08);
}

.detail-card__destination {
  font-weight: 700;
  color: #465467;
  font-size: 18px;
}

.detail-card__trip-id {
  color: #8a94a6;
  font-size: 12px;
  word-break: break-all;
}

.detail-card__rows {
  display: grid;
  gap: 10px;
  padding: 16px;
}

.detail-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  color: #475467;
  font-size: 14px;
}

.detail-row--total {
  padding-top: 10px;
  border-top: 1px solid rgba(98, 116, 164, 0.1);
  color: #2f4fa5;
  font-size: 13px;
}

.detail-row--sum {
  padding-top: 8px;
  border-top: 1px solid rgba(98, 116, 164, 0.08);
  color: #c2410c;
}
</style>

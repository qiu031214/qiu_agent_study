<script setup lang="ts">
import { message } from "ant-design-vue";
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { deleteTrip, getTripDetail, listTrips } from "../services/api";
import { useItineraryStore } from "../stores/itinerary";
import type { TripSummaryItem } from "../types";

const router = useRouter();
const { setItinerary } = useItineraryStore();

const loading = ref(false);
const items = ref<TripSummaryItem[]>([]);
const deletingTripId = ref("");

async function loadTrips() {
  loading.value = true;
  try {
    const response = await listTrips();
    items.value = response.items;
  } catch (error) {
    console.error(error);
    message.error("历史列表加载失败。");
  } finally {
    loading.value = false;
  }
}

async function openTrip(tripId: string) {
  try {
    const response = await getTripDetail(tripId);
    setItinerary(response.itinerary);
    message.success("已加载已保存行程。");
    router.push("/result");
  } catch (error) {
    console.error(error);
    message.error("读取行程详情失败。");
  }
}

async function removeTrip(tripId: string) {
  const confirmed = window.confirm("确定要删除这条已保存行程吗？删除后无法恢复。");
  if (!confirmed) {
    return;
  }

  deletingTripId.value = tripId;
  try {
    await deleteTrip(tripId);
    items.value = items.value.filter((item) => item.trip_id !== tripId);
    message.success("行程已删除。");
  } catch (error) {
    console.error(error);
    message.error("删除行程失败。");
  } finally {
    deletingTripId.value = "";
  }
}

onMounted(() => {
  void loadTrips();
});
</script>

<template>
  <section class="history-page">
    <div class="history-header">
      <h2>历史行程</h2>
      <button class="refresh-button" @click="loadTrips">刷新列表</button>
    </div>

    <div v-if="loading" class="history-state">正在加载历史列表...</div>
    <div v-else-if="items.length === 0" class="history-state">
      还没有保存的行程，生成并保存一条后就可以在这里看到。
    </div>

    <div v-else class="history-grid">
      <article
        v-for="item in items"
        :key="item.trip_id"
        class="history-card"
      >
        <div class="history-card__header">
          <span class="history-card__destination">{{ item.destination }}</span>
          <span class="history-card__trip-id">{{ item.trip_id }}</span>
        </div>
        <div class="history-card__summary">{{ item.summary }}</div>
        <div class="history-card__footer">
          <span class="history-card__date">{{ item.updated_at || item.created_at || "" }}</span>
          <div class="history-card__actions">
            <button
              class="history-card__action history-card__action--primary"
              @click="openTrip(item.trip_id)"
            >
              查看详情
            </button>
            <button
              class="history-card__action history-card__action--danger"
              :disabled="deletingTripId === item.trip_id"
              @click="removeTrip(item.trip_id)"
            >
              {{ deletingTripId === item.trip_id ? "删除中..." : "删除行程" }}
            </button>
          </div>
        </div>
      </article>
    </div>
  </section>
</template>

<style scoped>
.history-page {
  display: grid;
  gap: 18px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: end;
  gap: 16px;
  padding: 24px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
}

.history-header h2 {
  margin: 0;
  font-size: 28px;
  color: #31456a;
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

.history-state {
  padding: 28px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
  color: #667085;
  text-align: center;
}

.history-grid {
  display: grid;
  gap: 14px;
}

.history-card {
  padding: 22px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.92);
  box-shadow: 0 22px 55px rgba(98, 116, 164, 0.12);
}

.history-card__header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 10px;
}

.history-card__destination {
  font-weight: 700;
  font-size: 20px;
  color: #42558d;
}

.history-card__trip-id {
  color: #8a94a6;
  font-size: 12px;
  word-break: break-all;
}

.history-card__summary {
  color: #475467;
  font-size: 14px;
  line-height: 1.5;
  margin-bottom: 14px;
}

.history-card__footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border-top: 1px solid rgba(98, 116, 164, 0.08);
  padding-top: 14px;
}

.history-card__date {
  color: #8a94a6;
  font-size: 12px;
}

.history-card__actions {
  display: flex;
  gap: 10px;
}

.history-card__action {
  border: none;
  border-radius: 10px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.history-card__action--primary {
  background: linear-gradient(135deg, #7386e0 0%, #8f71d8 100%);
  color: #ffffff;
}

.history-card__action--danger {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}

.history-card__action:disabled {
  opacity: 0.7;
  cursor: wait;
}
</style>

import { createRouter, createWebHashHistory } from "vue-router";

import HistoryView from "../views/History.vue";
import HomeView from "../views/Home.vue";
import ResultView from "../views/Result.vue";
import TokenStatsView from "../views/TokenStats.vue";

const routes = [
  { path: "/", name: "home", component: HomeView },
  { path: "/result", name: "result", component: ResultView },
  { path: "/history", name: "history", component: HistoryView },
  { path: "/token-stats", name: "token-stats", component: TokenStatsView },
];

const router = createRouter({
  history: createWebHashHistory(),
  routes,
});

export default router;

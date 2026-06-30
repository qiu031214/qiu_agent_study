import { readonly, ref } from "vue";

import type { Itinerary } from "../types";

// 全局共享的行程状态，代替原来 App.vue 的 latestItinerary ref
const itinerary = ref<Itinerary | null>(null);

export function useItineraryStore() {
  function setItinerary(value: Itinerary) {
    itinerary.value = value;
  }

  function clearItinerary() {
    itinerary.value = null;
  }

  return {
    itinerary: readonly(itinerary),
    setItinerary,
    clearItinerary,
  };
}

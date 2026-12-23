import { defineStore } from "pinia";
import { sectorService } from "@/services/sectorService";
import { loadAllPages } from "@/services/pagination";

export const useSectorStore = defineStore("sector", {
  state: () => ({
    sectors: [],
    loading: false,
  }),
  getters: {
    getSectors: (state) => state.sectors,
  },
  actions: {
    async fetchSectors() {
      if (this.sectors.length > 0) {
        return;
      }
      this.loading = true;
      try {
        this.sectors = await loadAllPages((params) =>
          sectorService.getSectors(params)
        );
      } catch (error) {
        console.error("Ошибка при загрузке участков:", error);
      } finally {
        this.loading = false;
      }
    },
    async refreshSectors() {
      this.loading = true;
      try {
        this.sectors = await loadAllPages((params) =>
          sectorService.getSectors(params)
        );
      } catch (error) {
        console.error("Ошибка при обновлении участков:", error);
      } finally {
        this.loading = false;
      }
    },
  },
});

import { defineStore } from "pinia";
import { treeService } from "@/services/treeService";
import { useUiStore } from "./uiStore";

export const useTreeStore = defineStore("tree", {
  state: () => ({
    trees: [],
    loading: false,
  }),
  getters: {
    getTrees: (state) => state.trees,
  },
  actions: {
    async fetchTrees() {
      this.loading = true;
      try {
        const response = await treeService.getTrees();
        this.trees = response.data;
      } catch (error) {
        console.error("Ошибка при загрузке деревьев:", error);
        const uiStore = useUiStore();
        uiStore.showInfoDialog("Ошибка", "Не удалось загрузить данные о деревьях.");
      } finally {
        this.loading = false;
      }
    },
    async createTree(treeData) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        await treeService.createTree(treeData);
        // После создания дерева, вместо полного обновления списка, 
        // можно было бы просто добавить новый элемент в state.
        // Но для простоты и надежности пока оставим так.
        await this.fetchTrees(); 
        uiStore.closePanel();
        uiStore.showInfoDialog("Успех", "Новое растение успешно добавлено.");
      } catch (error) {
        console.error("Ошибка при создании дерева:", error);
        const errorDetail = error.response?.data?.detail || "Произошла ошибка";
        uiStore.showInfoDialog("Ошибка сохранения", errorDetail);
        throw error; 
      } finally {
        this.loading = false;
      }
    },

    async updateTree(treeData) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        const response = await treeService.updateTree(treeData.id, treeData);
        const index = this.trees.findIndex(t => t.id === treeData.id);
        if (index !== -1) {
          this.trees.splice(index, 1, response.data);
        }
        uiStore.closePanel();
        uiStore.showInfoDialog("Успех", "Данные о растении обновлены.");
      } catch (error) {
        console.error("Ошибка при обновлении дерева:", error);
        const errorDetail = error.response?.data?.detail || "Произошла ошибка";
        uiStore.showInfoDialog("Ошибка сохранения", errorDetail);
        throw error;
      } finally {
        this.loading = false;
      }
    },
  },
});

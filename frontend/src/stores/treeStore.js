import { defineStore } from "pinia";
import { treeService } from "@/services/treeService";
import { loadAllPages } from "@/services/pagination";
import { surveyService } from "@/services/surveyService";
import { surveyDefectService } from "@/services/surveyDefectService";
import { useUiStore } from "./uiStore";
import { getFullUrl } from "@/utils/url";

const transformPhotos = (photos) => {
  if (!photos || photos.length === 0) return [];
  return photos.map((photo) => ({
    ...photo,
    file_path: getFullUrl(photo.file_path),
    thumbnail_path: getFullUrl(photo.thumbnail_path),
  }));
};

const transformSurvey = (survey) => {
  if (!survey) return survey;
  const newSurvey = { ...survey };
  if (newSurvey.tree_photos) {
    newSurvey.tree_photos = transformPhotos(newSurvey.tree_photos);
  }
  if (newSurvey.survey_defects) {
    newSurvey.survey_defects = newSurvey.survey_defects.map(defect => ({
      ...defect,
      photos: transformPhotos(defect.photos)
    }));
  }
  return newSurvey;
};

const transformTree = (tree) => {
  if (!tree) return tree;
  const newTree = { ...tree };
  if (newTree.surveys && newTree.surveys.length > 0) {
    newTree.surveys = newTree.surveys.map(transformSurvey);
  }
  return newTree;
};

export const useTreeStore = defineStore("tree", {
  state: () => ({
    trees: [],
    loading: false,
    mapRevision: 0,
  }),

  getters: {
    getTrees: (state) => state.trees,
  },

  actions: {
    async _refetchTree(treeId, refreshMap = true) {
      try {
        const response = await treeService.getTreeById(treeId);
        const updatedTree = transformTree(response.data);
        const index = this.trees.findIndex((t) => t.id === updatedTree.id);
        if (index !== -1) {
          this.trees.splice(index, 1, updatedTree);
        } else {
          this.trees.push(updatedTree);
        }
        if (refreshMap) this.mapRevision++;
        return updatedTree;
      } catch (error) {
        console.error(`Ошибка при пере-загрузке дерева ${treeId}:`, error);
        const uiStore = useUiStore();
        uiStore.showInfoDialog(
          "Ошибка",
          "Не удалось обновить данные о дереве."
        );
      }
    },

    async fetchTrees() {
      this.loading = true;
      try {
        const trees = await loadAllPages((params) =>
          treeService.getTrees(params)
        );
        this.trees = trees.map(transformTree);
      } catch (error) {
        console.error("Ошибка при загрузке деревьев:", error);
        const uiStore = useUiStore();
        uiStore.showInfoDialog(
          "Ошибка",
          "Не удалось загрузить данные о деревьях."
        );
      } finally {
        this.loading = false;
      }
    },

    async createTree(treeData) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        const response = await treeService.createTree(treeData);
        this.trees.push(transformTree(response.data));
        this.mapRevision++;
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
        const updatedTree = transformTree(response.data);
        const index = this.trees.findIndex((t) => t.id === updatedTree.id);
        if (index !== -1) {
          this.trees.splice(index, 1, updatedTree);
        }
        this.mapRevision++;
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

    async createSurvey(surveyData) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        const response = await surveyService.createSurvey(surveyData);
        const createdSurvey = response.data;
        await this._refetchTree(createdSurvey.tree_id);
        uiStore.closePanel();
        uiStore.showInfoDialog("Успех", "Новое обследование создано.");
      } catch (error) {
        console.error("Ошибка при создании обследования:", error);
        uiStore.showInfoDialog("Ошибка", "Не удалось создать обследование.");
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async updateSurvey(surveyId, surveyData, treeId) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        await surveyService.updateSurvey(surveyId, surveyData);
        await this._refetchTree(treeId);
        uiStore.closePanel();
        uiStore.showInfoDialog("Успех", "Обследование обновлено.");
      } catch (error) {
        console.error("Ошибка при обновлении обследования:", error);
        uiStore.showInfoDialog("Ошибка", "Не удалось обновить обследование.");
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async removePhoto(photoId, treeId) {
      const uiStore = useUiStore();
      try {
        await surveyService.removePhoto(photoId);
        await this._refetchTree(treeId);
        uiStore.showInfoDialog("Успех", "Фотография удалена.");
      } catch (e) {
        console.error("Ошибка при удалении фотографии:", e);
        uiStore.showInfoDialog("Ошибка", "Не удалось удалить фотографию.");
        throw e;
      }
    },

    async createDefect(surveyId, defectData, status, treeId) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        await surveyDefectService.createDefect(surveyId, defectData, status);
        await this._refetchTree(treeId);
        uiStore.showInfoDialog("Успех", "Дефект успешно добавлен.");
      } catch (error) {
        console.error("Ошибка при создании дефекта:", error);
        uiStore.showInfoDialog("Ошибка", "Не удалось добавить дефект.");
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async updateDefect(defectId, defectData, treeId) {
      const uiStore = useUiStore();
      this.loading = true;
      try {
        await surveyDefectService.updateDefect(defectId, defectData);
        await this._refetchTree(treeId);
        uiStore.showInfoDialog("Успех", "Данные о дефекте обновлены.");
      } catch (error) {
        console.error("Ошибка при обновлении дефекта:", error);
        uiStore.showInfoDialog("Ошибка", "Не удалось обновить дефект.");
        throw error;
      } finally {
        this.loading = false;
      }
    },

    async deleteDefect(defectId, treeId) {
      const uiStore = useUiStore();
      try {
        await surveyDefectService.deleteDefect(defectId);
        await this._refetchTree(treeId);
        uiStore.showInfoDialog("Успех", "Дефект удален.");
      } catch (error) {
        console.error("Ошибка при удалении дефекта:", error);
        uiStore.showInfoDialog("Ошибка", "Не удалось удалить дефект.");
        throw error;
      }
    },
  },
});

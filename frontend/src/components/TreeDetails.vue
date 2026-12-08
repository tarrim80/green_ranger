<template>
  <v-container v-if="tree">
    <v-row align="start">
      <v-col class="flex-grow-1">
        <div class="d-flex ga-2 mb-2">
          <v-chip
            v-if="tree.is_emergency"
            size="small"
            color="error"
            variant="flat"
          >
            Потенциально опасное
          </v-chip>
          <v-chip
            v-if="tree.condition"
            size="small"
            variant="flat"
            :color="getTreeConditionColor(tree.condition)"
          >
            {{ tree.condition }}
          </v-chip>
        </div>

        <h5 class="text-h5">{{ tree.species }}</h5>
        <div class="text-caption">{{ tree.planting }}</div>

        <p v-if="tree.description" class="mt-2 text-body-2">{{ tree.description }}</p>
      </v-col>

      <v-col v-if="latestPhotos.length > 0" cols="auto">
        <div class="d-flex ga-2 flex-wrap justify-end">
          <v-img
            v-for="photo in latestPhotos"
            :key="photo.id"
            :src="photo.thumbnail_path"
            width="60"
            height="60"
            aspect-ratio="1"
            cover
            class="rounded border"
            style="cursor: pointer;"
            @click="openGallery"
          ></v-img>
        </div>
      </v-col>
    </v-row>

    <v-row>
      <v-col class="d-flex ga-2">
        <v-btn
          v-if="canEditTree"
          @click="onEditTree"
          color="primary"
          variant="tonal"
          size="small"
        >Редактировать</v-btn>
        <v-btn
          v-if="canAddContent"
          @click="onCreateSurvey"
          color="primary"
          variant="flat"
          size="small"
        >Новое обследование</v-btn>
      </v-col>
    </v-row>

    <v-divider class="my-4"></v-divider>

    <v-row>
      <v-col>
        <h6 class="text-subtitle-1">Актуальное обследование</h6>
        
        <div v-if="latestSurvey" class="mt-2">
          <div
            class="mb-3"
            style="border: 1px solid #e0e0e0; border-radius: 4px; overflow: hidden; background-color: #fafafa;"
          >
            <v-list-item
              :title="`Обследование от ${new Date(latestSurvey.created_at).toLocaleDateString()}`"
              :subtitle="`Состояние: ${latestSurvey.condition}`"
              class="pt-3 pb-3"
              style="background-color: transparent;"
            >
              <template #append>
                <v-btn
                  v-if="latestSurvey.survey_defects?.length || canAddDefect(latestSurvey)"
                  :icon="latestSurvey.survey_defects?.length ? 'mdi-format-list-bulleted' : 'mdi-plus'"
                  :aria-label="latestSurvey.survey_defects?.length ? 'Показать дефекты' : 'Добавить дефект'"
                  :title="latestSurvey.survey_defects?.length ? 'Показать дефекты' : 'Добавить дефект'"
                  variant="text"
                  size="small"
                  @click="onDefectAction(latestSurvey)"
                />
                <v-btn
                  v-if="canEditSurvey(latestSurvey)"
                  @click="onEditSurvey(latestSurvey)"
                  icon="mdi-pencil"
                  variant="text"
                  size="small"
                ></v-btn>
              </template>
            </v-list-item>
            <div
              :style="{ backgroundColor: getSurveyStatusProps(latestSurvey.survey_status).color }"
              class="px-4 py-1"
            >
              <span class="text-white text-body-2">
                Статус: {{ latestSurvey.survey_status }}
              </span>
            </div>
          </div>
        </div>

        <p v-else class="text-body-2 text-grey">Для этого растения обследований еще не проводилось.</p>

        <v-expansion-panels v-if="previousSurveys.length > 0" class="mt-4">
          <v-expansion-panel>
            <v-expansion-panel-title>
              Предыдущие обследования
            </v-expansion-panel-title>
            <v-expansion-panel-text class="pa-0">
              <v-list lines="one" density="compact" class="pa-0">
                <div
                  v-for="survey in previousSurveys"
                  :key="survey.id"
                  class="ma-1"
                  style="border: 1px solid #e0e0e0; border-radius: 4px; overflow: hidden;"
                >
                  <v-list-item
                    :title="new Date(survey.created_at).toLocaleDateString()"
                    :subtitle="survey.condition"
                    class="py-1"
                    style="background-color: #ededed;"
                  >
                    <template #append>
                      <v-btn
                        v-if="survey.survey_defects?.length || canAddDefect(survey)"
                        :icon="survey.survey_defects?.length ? 'mdi-format-list-bulleted' : 'mdi-plus'"
                        :aria-label="survey.survey_defects?.length ? 'Показать дефекты' : 'Добавить дефект'"
                        :title="survey.survey_defects?.length ? 'Показать дефекты' : 'Добавить дефект'"
                        variant="text"
                        size="small"
                        @click="onDefectAction(survey)"
                      />
                      <v-btn
                        v-if="canEditSurvey(survey)"
                        @click="onEditSurvey(survey)"
                        icon="mdi-pencil"
                        variant="text"
                        size="x-small"
                      ></v-btn>
                    </template>
                  </v-list-item>
                  <div
                    :style="{ backgroundColor: getSurveyStatusProps(survey.survey_status).color }"
                    class="px-3 py-1"
                  >
                    <span class="text-white text-caption">
                      {{ survey.survey_status }}
                    </span>
                  </div>
                </div>
              </v-list>
            </v-expansion-panel-text>
          </v-expansion-panel>
        </v-expansion-panels>
      </v-col>
    </v-row>

    <v-dialog v-model="isGalleryOpen" max-width="80vw">
      <v-card>
        <photo-gallery :items="latestPhotos" readonly />
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn text @click="isGalleryOpen = false">Закрыть</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

  </v-container>
</template>

<script setup>
import { ref, computed } from 'vue';
import { useTreeStore } from '@/stores/treeStore';
import { useUiStore } from '@/stores/uiStore';
import { useAuthStore } from '@/stores/authStore';
import { useSectorStore } from '@/stores/sectorStore';
import { ROLES } from '@/constants/roles';
import { useStatusDisplay } from '@/composables/useStatusDisplay.js';
import { TREE_CONDITIONS } from '@/constants/tree_conditions';
import { SURVEY_STATUSES } from '@/constants/survey_statuses';

import TreeForm from "@/components/TreeForm.vue";
import SurveyForm from "@/components/SurveyForm.vue";
import PhotoGallery from "@/components/PhotoGallery.vue";
import SurveyDefectForm from "@/components/SurveyDefectForm.vue";
import SurveyDefectTable from "@/components/SurveyDefectTable.vue";

const props = defineProps({
  tree: {
    type: Object,
    required: true,
  },
});

const treeStore = useTreeStore();
const uiStore = useUiStore();
const authStore = useAuthStore();
const sectorStore = useSectorStore();

const isGalleryOpen = ref(false);

const currentTree = computed(() =>
  treeStore.getTrees.find(item => item.id === props.tree.id) ?? props.tree
);

const sortedSurveys = computed(() => {
  return [...(currentTree.value.surveys ?? [])].sort(
    (a, b) => new Date(b.created_at) - new Date(a.created_at)
  );
});

const latestSurvey = computed(() => {
  return sortedSurveys.value.length > 0 ? sortedSurveys.value[0] : null;
});

const previousSurveys = computed(() => {
  return sortedSurveys.value.length > 1 ? sortedSurveys.value.slice(1) : [];
});

const latestPhotos = computed(() => {
  if (!sortedSurveys.value || sortedSurveys.value.length === 0) {
    return [];
  }
  const surveyWithPhotos = sortedSurveys.value.find(
    (survey) => survey.tree_photos && survey.tree_photos.length > 0
  );
  return surveyWithPhotos ? surveyWithPhotos.tree_photos : [];
});

const canAddContent = computed(() => {
  const userRole = authStore.userRole;
  const isAccessUser = userRole === ROLES.ADMIN || userRole === ROLES.CURATOR || userRole === ROLES.VOLUNTEER;
  const isTreeNotRemoved = props.tree.condition !== TREE_CONDITIONS.REMOVED;
  return isAccessUser && isTreeNotRemoved;
});

const canEditTree = computed(() => {
  const userRole = authStore.userRole;
  const currentUserId = authStore.currentUser?.id;
  const sector = sectorStore.getSectors.find(s => s.id === props.tree.sector_id);
  const isCurator = sector && sector.curator.id === currentUserId;
  const isAdmin = userRole === ROLES.ADMIN;
  const isCreator = props.tree.author?.id === currentUserId;
  const isTreeNotRemoved = props.tree.condition !== TREE_CONDITIONS.REMOVED;
  return isAdmin || isCurator || isCreator && isTreeNotRemoved;
});

const { getSurveyStatusProps, getTreeConditionColor } = useStatusDisplay();

const canEditSurvey = (survey) => {
  const userRole = authStore.userRole;
  if (userRole === ROLES.ADMIN || userRole === ROLES.CURATOR) {
    return true;
  }
  if (userRole === ROLES.VOLUNTEER && survey.author?.id === authStore.currentUser?.id) {
    return (
      survey.survey_status === SURVEY_STATUSES.ON_REVIEW ||
      survey.survey_status === SURVEY_STATUSES.NEEDS_CORRECTION
    );
  }
  return false;
};

const canManageDefects = (survey) => {
  if (authStore.userRole === ROLES.CURATOR) {
    const sectorId = props.tree.sector?.id ?? props.tree.sector_id;
    const sector = sectorStore.getSectors.find(item => item.id === sectorId);
    return sector?.curator?.id === authStore.currentUser?.id && !!sector?.curator;
  }
  return canEditSurvey(survey);
};

const canAddDefect = survey =>
  survey.survey_status === SURVEY_STATUSES.NEEDS_CORRECTION && canManageDefects(survey);

const onDefectAction = (survey) => {
  if (survey.survey_defects?.length) {
    showDefects(survey);
  } else {
    openDefectForm(survey);
  }
};

const showDefects = (survey) => {
  const treeId = props.tree.id;
  const canEdit = canManageDefects(survey);
  uiStore.openBottomPanel(SurveyDefectTable, "Дефекты обследования", {
    getDefects: () => {
      const tree = treeStore.getTrees.find(item => item.id === treeId);
      return tree?.surveys?.find(item => item.id === survey.id)?.survey_defects
        ?? survey.survey_defects ?? [];
    },
    canEdit,
    canAdd: canAddDefect(survey),
    canDelete: canEdit && [ROLES.ADMIN, ROLES.CURATOR].includes(authStore.userRole),
    onAdd: () => openDefectForm(survey),
    onEdit: defect => openDefectForm(survey, defect),
    onDelete: defect => uiStore.showConfirmDialog({
      title: "Удаление дефекта",
      text: "Удалить выбранный дефект и его фотографии?",
      onConfirm: async () => {
        try {
          await treeStore.deleteDefect(defect.id, treeId);
        } catch {
          return;
        }
      },
    }),
    onClose: () => uiStore.closeBottomPanel(),
  });
};

const openDefectForm = (survey, defect = null) => {
  if (!defect && !canAddDefect(survey)) return;
  const treeId = props.tree.id;
  uiStore.openBottomPanel(SurveyDefectForm, defect ? "Редактирование дефекта" : "Новый дефект", {
    initialData: defect,
    onSave: defect
      ? data => treeStore.updateDefect(defect.id, data, treeId)
      : (data, status) => treeStore.createDefect(survey.id, data, status, treeId),
    onDeletePhoto: photoId => treeStore.removePhoto(photoId, treeId),
    onClose: () => survey.survey_defects?.length ? showDefects(survey) : uiStore.closeBottomPanel(),
    onSaved: () => showDefects(survey),
  });
};

const openGallery = () => {
  isGalleryOpen.value = true;
};

const onEditTree = () => {
  const editProps = {
    initialData: props.tree,
    onSave: (treeData) => treeStore.updateTree(treeData),
  };
  uiStore.openPanel(TreeForm, "Редактирование растения", editProps);
};

const onCreateSurvey = () => {
  const surveyProps = {
    treeId: props.tree.id,
    onSave: (surveyData) => treeStore.createSurvey(surveyData),
  };
  uiStore.openPanel(SurveyForm, "Новое обследование", surveyProps);
};

const onEditSurvey = (survey) => {
  const surveyProps = {
    treeId: survey.tree_id,
    initialData: survey,
    onSave: (surveyData) => treeStore.updateSurvey(survey.id, surveyData, survey.tree_id),
    onDeletePhoto: (photoId) => treeStore.removePhoto(photoId, survey.tree_id),
  };
  uiStore.openPanel(SurveyForm, "Редактирование обследования", surveyProps);
};

</script>

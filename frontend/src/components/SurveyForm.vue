<template>
  <v-form ref="formRef" @submit.prevent="save">
    <v-container>
      <v-row>
        <v-col cols="12">
          <v-select
            v-if="isEditMode && canChangeStatus"
            v-model="form.survey_status"
            :items="statusOptions"
            item-title="text"
            item-value="value"
            label="Статус обследования"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-select>

          <v-text-field
            v-model.number="form.age"
            label="Возраст"
            type="number"
            min="0"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-text-field>

          <v-text-field
            v-model.number="form.height"
            label="Высота, м"
            type="number"
            min="0"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-text-field>

          <v-text-field
            v-model.number="form.diameter"
            label="Диаметр ствола, см"
            type="number"
            min="0"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-text-field>

          <v-text-field
            v-model.number="form.trunk_count"
            label="Кол-во стволов"
            type="number"
            min="1"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-text-field>

          <v-select
            v-model="form.condition"
            :items="conditionOptions"
            item-title="text"
            item-value="value"
            label="Состояние"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-select>

          <v-checkbox
            v-model="form.is_emergency_report"
            label="Потенциально опасное"
            density="compact"
            hide-details="auto"
            class="mb-4"
          ></v-checkbox>

          <v-textarea
            v-model="form.note"
            label="Примечание"
            auto-grow
            rows="3"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-textarea>
        </v-col>
      </v-row>
      <v-row v-if="isEditMode && form.existingPhotos.length > 0">
        <v-col cols="12" class="py-1">
          <p class="text-subtitle-2">Текущие фото</p>
        </v-col>
        <v-col
          v-for="photo in form.existingPhotos"
          :key="photo.id"
          cols="auto"
        >
          <div class="thumbnail-container">
            <v-img
              :src="photo.thumbnail_path"
              width="100"
              height="100"
              aspect-ratio="1"
              cover
              class="rounded border"
            ></v-img>
            <v-btn
              icon
              size="x-small"
              class="delete-btn"
              @click="handleDeletePhoto(photo.id)"
              title="Удалить фото"
            >
              <v-icon>mdi-close-circle</v-icon>
            </v-btn>
          </div>
        </v-col>
      </v-row>
      <v-row align="center">
        <v-col cols="12">
          <v-file-input
                ref="fileInput"
                v-model="newlySelectedFiles"
                multiple
                accept="image/*"
                class="d-none"
            ></v-file-input>  
          <v-btn
              @click="triggerFileInput"
              title="Добавить фото"
              >
              <v-icon left>mdi-camera</v-icon>
              <v-icon>mdi-plus</v-icon>
            </v-btn>
        </v-col>
        <v-col cols="12" v-if="form.newPhotos.length > 0">
             <div class="d-flex flex-wrap ga-2">
                <v-chip
                    v-for="(file, index) in form.newPhotos"
                    :key="`${file.name}-${file.lastModified}`"
                    closable
                    @click:close="removeNewPhoto(index)"
                >
                    {{ file.name }}
                </v-chip>
            </div>
        </v-col>
      </v-row>
    </v-container>
    <v-card-actions class="px-4">
      <v-spacer></v-spacer>
      <v-btn variant="text" @click="cancel">Отмена</v-btn>
      <v-btn color="primary" variant="flat" type="submit">Сохранить</v-btn>
    </v-card-actions>
  </v-form>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue';
import { useUiStore } from '@/stores/uiStore';
import { useAuthStore } from '@/stores/authStore';
import { ROLES } from '@/constants/roles';
import { TREE_CONDITIONS } from '@/constants/tree_conditions.js';
import { SURVEY_STATUSES } from '@/constants/survey_statuses.js';

const props = defineProps({
  treeId: {
    type: Number,
    required: true,
  },
  initialData: {
    type: Object,
    default: null,
  },
  onSave: {
    type: Function,
    required: true,
  },
  onDeletePhoto: {
    type: Function,
    default: () => {},
  },
});

const uiStore = useUiStore();
const authStore = useAuthStore();
const formRef = ref(null);
const fileInput = ref(null);
const newlySelectedFiles = ref([]);

const isEditMode = computed(() => !!props.initialData);

const canChangeStatus = computed(() => {
  const userRole = authStore.userRole;
  return userRole === ROLES.ADMIN || userRole === ROLES.CURATOR;
});

const form = reactive({
  id: null,
  age: null,
  height: null,
  diameter: null,
  trunk_count: 1,
  condition: TREE_CONDITIONS.HEALTHY,
  is_emergency_report: false,
  note: '',
  survey_status: SURVEY_STATUSES.ON_REVIEW,
  newPhotos: [],
  existingPhotos: [],
  tree_id: props.treeId,
});

watch(newlySelectedFiles, (selection) => {
  if (selection.length > 0) {
    form.newPhotos.push(...selection);
    newlySelectedFiles.value = []; 
  }
});

const triggerFileInput = () => {
  fileInput.value.click();
};
const removeNewPhoto = (index) => {
  form.newPhotos.splice(index, 1);
};

watch(() => props.initialData, (data) => {
  if (data) {
    form.id = data.id;
    form.age = data.age;
    form.height = data.height;
    form.diameter = data.diameter;
    form.trunk_count = data.trunk_count;
    form.condition = data.condition;
    form.is_emergency_report = data.is_emergency_report;
    form.note = data.note;
    form.survey_status = data.survey_status;
    form.newPhotos = [];
    form.existingPhotos = data.tree_photos || [];
    form.tree_id = data.tree_id;
  } else {
    form.id = null;
    form.age = null;
    form.height = null;
    form.diameter = null;
    form.trunk_count = 1;
    form.condition = TREE_CONDITIONS.HEALTHY;
    form.is_emergency_report = false;
    form.note = '';
    form.survey_status = SURVEY_STATUSES.ON_REVIEW;
    form.newPhotos = [];
    form.existingPhotos = [];
    form.tree_id = props.treeId;
  }
}, { immediate: true, deep: true });

const rules = {
  requiredPhotos: () => {
    if (isEditMode.value) {
      return (form.existingPhotos.length + form.newPhotos.length > 0) || 'Обследование должно содержать хотя бы одно фото.';
    }
    return (form.newPhotos.length > 0) || 'Необходимо загрузить хотя бы одно фото.';
  }
};

const conditionOptions = computed(() => 
  Object.values(TREE_CONDITIONS).map(value => ({ value: value, text: value }))
);

const statusOptions = computed(() => 
  Object.values(SURVEY_STATUSES).map(value => ({ value: value, text: value }))
);

const handleDeletePhoto = (photoId) => {
  form.existingPhotos = form.existingPhotos.filter(p => p.id !== photoId);
  props.onDeletePhoto(photoId);
};

const save = async () => {
  if (!formRef.value) return;
  const { valid } = await formRef.value.validate();
  if (!valid) return;

  const formData = new FormData();

  if (form.newPhotos && form.newPhotos.length > 0) {
    for (const photo of form.newPhotos) {
      formData.append('files', photo);
    }
  }

  Object.keys(form).forEach(key => {
    if (key !== 'newPhotos' && key !== 'existingPhotos') {
      const value = form[key];
      if (value !== null && value !== undefined) {
        formData.append(key, value);
      }
    }
  });

  props.onSave(formData);
  uiStore.closePanel();
};

const cancel = () => {
  uiStore.closePanel();
};
</script>

<style scoped>
.thumbnail-container {
  position: relative;
  display: inline-block;
}

.delete-btn {
  position: absolute;
  top: -10px;
  right: -10px;
  background-color: rgba(255, 255, 255, 0.8);
}
</style>

<template>
  <v-form ref="formRef" @submit.prevent="save">
    <v-container>
      <v-row>
        <v-col cols="12">
          <v-select
            v-model="form.defect_type_id"
            :items="defectTypes"
            item-title="name"
            item-value="id"
            label="Вид дефекта"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
            :rules="[rules.required]"
          ></v-select>

          <v-select
            v-model="form.defect_status"
            :items="statusOptions"
            item-title="text"
            item-value="value"
            label="Статус дефекта"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
            :rules="[rules.required]"
          ></v-select>

          <v-textarea
            v-model="form.description"
            label="Описание дефекта"
            auto-grow
            rows="3"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mb-4"
          ></v-textarea>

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

          <v-file-input
            v-model="form.newPhotos"
            :label="isEditMode ? 'Добавить новые фото' : 'Фотографии дефекта'"
            :rules="[rules.requiredPhotos]"
            multiple
            chips
            accept="image/*"
            density="compact"
            hide-details="auto"
            variant="outlined"
            class="mt-4"
          ></v-file-input>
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
import { ref, reactive, computed, watch, onMounted } from 'vue';
import { useUiStore } from '@/stores/uiStore';
import { useDefectTypeStore } from '@/stores/defectTypeStore';
import { DEFECT_STATUSES } from '@/constants/defect_statuses.js';

const props = defineProps({
  surveyId: {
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
const defectTypeStore = useDefectTypeStore();
const formRef = ref(null);

const isEditMode = computed(() => !!props.initialData);

const form = reactive({
  id: null,
  defect_type_id: null,
  description: '',
  defect_status: DEFECT_STATUSES.ACTIVE,
  newPhotos: [],
  existingPhotos: [],
  survey_id: props.surveyId,
});

const defectTypes = computed(() => defectTypeStore.getDefectTypes);

watch(() => props.initialData, (data) => {
  if (data) {
    form.id = data.id;
    form.defect_type_id = data.defect_type.id;
    form.description = data.description;
    form.defect_status = data.defect_status;
    form.newPhotos = [];
    form.existingPhotos = data.photos || [];
    form.survey_id = data.survey_id;
  } else {
    form.id = null;
    form.defect_type_id = null;
    form.description = '';
    form.defect_status = DEFECT_STATUSES.ACTIVE;
    form.newPhotos = [];
    form.existingPhotos = [];
    form.survey_id = props.surveyId;
  }
}, { immediate: true, deep: true });

onMounted(() => {
  defectTypeStore.fetchDefectTypes();
});

const rules = {
  required: (value) => !!value || 'Поле обязательно для заполнения',
  requiredPhotos: () => {
    if (isEditMode.value) {
      return (form.existingPhotos.length + form.newPhotos.length > 0) || 'Дефект должен содержать хотя бы одно фото.';
    }
    return (form.newPhotos.length > 0) || 'Необходимо загрузить хотя бы одно фото.';
  }
};

const statusOptions = computed(() => 
  Object.values(DEFECT_STATUSES).map(value => ({ value: value, text: value }))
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
    if (key !== 'newPhotos' && key !== 'existingPhotos' && key !== 'id') {
      const value = form[key];
      if (value !== null && value !== undefined) {
        formData.append(key, value);
      }
    }
  });

  props.onSave(formData);
  uiStore.closeBottomPanel();
};

const cancel = () => {
  uiStore.closeBottomPanel();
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

<template>
  <v-form ref="formRef" @submit.prevent="save">
    <h2 class="text-subtitle-1 px-4 pt-3">{{ isEditMode ? 'Редактирование дефекта' : 'Новый дефект' }}</h2>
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
            :disabled="isEditMode"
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
                  :disabled="saving || form.existingPhotos.length === 1"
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
      <v-btn variant="text" :disabled="saving" @click="emit('close')">Отмена</v-btn>
      <v-btn color="primary" variant="flat" type="submit" :loading="saving">Сохранить</v-btn>
    </v-card-actions>
  </v-form>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue';
import { useDefectTypeStore } from '@/stores/defectTypeStore';
import { DEFECT_STATUSES } from '@/constants/defect_statuses.js';

const props = defineProps({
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

const emit = defineEmits(['close', 'saved']);
const defectTypeStore = useDefectTypeStore();
const formRef = ref(null);
const saving = ref(false);

const isEditMode = computed(() => !!props.initialData);

const form = reactive({
  defect_type_id: null,
  description: '',
  defect_status: DEFECT_STATUSES.ACTIVE,
  newPhotos: [],
  existingPhotos: [],
});

const defectTypes = computed(() => defectTypeStore.getDefectTypes);

watch(() => props.initialData, (data) => {
  if (data) {
    form.defect_type_id = data.defect_type.id;
    form.description = data.description;
    form.defect_status = data.defect_status;
    form.newPhotos = [];
    form.existingPhotos = data.photos || [];
  } else {
    form.defect_type_id = null;
    form.description = '';
    form.defect_status = DEFECT_STATUSES.ACTIVE;
    form.newPhotos = [];
    form.existingPhotos = [];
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

const handleDeletePhoto = async (photoId) => {
  if (saving.value) return;
  saving.value = true;
  try {
    await props.onDeletePhoto(photoId);
    form.existingPhotos = form.existingPhotos.filter(p => p.id !== photoId);
  } catch {
    return;
  } finally {
    saving.value = false;
  }
};

const save = async () => {
  if (!formRef.value || saving.value) return;
  const { valid } = await formRef.value.validate();
  if (!valid) return;

  saving.value = true;
  try {
    if (isEditMode.value) {
      await props.onSave({
        description: form.description ?? '',
        defect_status: form.defect_status,
        files: form.newPhotos,
      });
    } else {
      const data = new FormData();
      data.append('defect_type_id', form.defect_type_id);
      if (form.description) data.append('description', form.description);
      form.newPhotos.forEach(file => data.append('files', file));
      await props.onSave(data, form.defect_status);
    }
    emit('saved');
  } catch {
    return;
  } finally {
    saving.value = false;
  }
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

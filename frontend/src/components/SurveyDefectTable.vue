<template>
  <v-card class="defects-table-card" tile elevation="4">
    <v-card-title class="d-flex align-center py-2 px-4">
      <span class="text-subtitle-1 font-weight-bold">Дефекты обследования</span>
      <v-spacer></v-spacer>
      <v-btn
        color="primary"
        prepend-icon="mdi-plus"
        variant="flat"
        size="small"
        @click="$emit('add')"
      >
        Добавить дефект
      </v-btn>
      <v-btn icon="mdi-close" variant="text" size="small" @click="$emit('close')" class="ml-2"></v-btn>
    </v-card-title>
    
    <v-table density="compact" fixed-header height="calc(33vh - 48px)">
      <thead>
        <tr>
          <th class="text-left">Вид дефекта</th>
          <th class="text-left">Дата регистрации</th>
          <th class="text-left">Статус</th>
          <th class="text-left">Фото</th>
          <th class="text-right">Действия</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="defect in defects" :key="defect.id">
          <td>{{ defect.defect_type?.name }}</td>
          <td>{{ surveyDate ? new Date(surveyDate).toLocaleDateString() : '-' }}</td>
          <td>
            <v-chip size="x-small" :color="getStatusColor(defect.defect_status)" variant="flat">
              {{ defect.defect_status }}
            </v-chip>
          </td>
          <td>
            <div v-if="defect.photos && defect.photos.length > 0" class="photo-thumbnail" @click="openGallery(defect.photos)">
              <v-img
                :src="defect.photos[defect.photos.length - 1].thumbnail_path"
                width="40"
                height="40"
                cover
                class="rounded border"
              ></v-img>
              <v-badge
                :content="defect.photos.length"
                color="grey-darken-1"
                overlap
                offset-x="0"
                offset-y="0"
                class="photo-count-badge"
              ></v-badge>
            </div>
            <span v-else class="text-caption text-grey">Нет фото</span>
          </td>
          <td class="text-right">
            <v-btn
              icon="mdi-pencil"
              variant="text"
              size="x-small"
              color="primary"
              @click="$emit('edit', defect)"
            ></v-btn>
            <v-btn
              icon="mdi-delete"
              variant="text"
              size="x-small"
              color="error"
              @click="$emit('delete', defect)"
            ></v-btn>
          </td>
        </tr>
        <tr v-if="defects.length === 0">
          <td colspan="5" class="text-center py-4 text-grey">
            Дефекты еще не зарегистрированы.
          </td>
        </tr>
      </tbody>
    </v-table>

    <v-dialog v-model="isGalleryOpen" max-width="80vw">
      <v-card>
        <photo-gallery :items="galleryPhotos" readonly />
        <v-card-actions>
          <v-spacer></v-spacer>
          <v-btn text @click="isGalleryOpen = false">Закрыть</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>

<script setup>
import { ref } from 'vue';
import PhotoGallery from '@/components/PhotoGallery.vue';

const props = defineProps({
  defects: {
    type: Array,
    default: () => [],
  },
  surveyDate: {
    type: String,
    default: '',
  },
});

const emit = defineEmits(['add', 'edit', 'delete', 'close']);

const isGalleryOpen = ref(false);
const galleryPhotos = ref([]);

const getStatusColor = (status) => {
  switch (status) {
    case 'Актуален': return 'error';
    case 'В работе': return 'warning';
    case 'Устранён': return 'success';
    case 'Не требует действий': return 'grey';
    case 'На наблюдении': return 'info';
    default: return 'primary';
  }
};

const openGallery = (photos) => {
  galleryPhotos.value = photos;
  isGalleryOpen.value = true;
};
</script>

<style scoped>
.defects-table-card {
  height: 33vh;
  display: flex;
  flex-direction: column;
}

.photo-thumbnail {
  position: relative;
  cursor: pointer;
  display: inline-block;
  vertical-align: middle;
}

.photo-count-badge {
  position: absolute;
  bottom: -5px;
  right: -5px;
}

:deep(.v-table__wrapper) {
  flex-grow: 1;
}
</style>

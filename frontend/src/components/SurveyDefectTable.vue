<template>
  <Teleport to="body" :disabled="!floating">
  <section ref="panel" class="defect-window" :class="{ 'defect-window--floating': floating }" :style="floatingStyle" aria-label="Дефекты обследования">
  <v-card class="defects-table-card" tile elevation="4">
    <v-card-title
      class="defect-window-title d-flex align-center py-2 px-4"
      @pointerdown="startDrag"
      @pointermove="moveDrag"
      @lostpointercapture="stopDrag"
      @dblclick.self="toggleFloating"
    >
      <span class="text-subtitle-1 font-weight-bold">Дефекты обследования</span>
      <v-btn
        v-if="canAdd"
        color="primary"
        icon="mdi-plus"
        variant="text"
        size="small"
        class="ml-2"
        aria-label="Добавить дефект"
        title="Добавить дефект"
        @click="$emit('add')"
      />
      <v-spacer></v-spacer>
      <v-btn
        :icon="floating ? 'mdi-dock-bottom' : 'mdi-open-in-new'"
        :aria-label="floating ? 'Закрепить таблицу' : 'Открепить таблицу'"
        :title="floating ? 'Закрепить таблицу' : 'Открепить таблицу'"
        variant="text"
        size="small"
        @click="toggleFloating"
      />
      <v-btn icon="mdi-close" aria-label="Закрыть таблицу" variant="text" size="small" @click="$emit('close')" />
    </v-card-title>
    
    <v-table v-if="defects.length" density="compact" fixed-header :height="floating ? undefined : 'calc(33dvh - 56px)'">
      <thead>
        <tr>
          <th class="text-left">Вид дефекта</th>
          <th class="text-left">Дата регистрации</th>
          <th class="text-left">Статус</th>
          <th class="text-left">Фото</th>
          <th v-if="canEdit || canDelete" class="text-right">Действия</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="defect in defects" :key="defect.id">
          <td>{{ defect.defect_type?.name }}</td>
          <td>{{ defect.created_at ? new Date(defect.created_at).toLocaleDateString() : '—' }}</td>
          <td>
            <v-chip size="x-small" :color="getStatusColor(defect.defect_status)" variant="flat">
              {{ defect.defect_status }}
            </v-chip>
          </td>
          <td>
            <button v-if="defect.photos?.length" type="button" class="photo-thumbnail" :aria-label="`Открыть фотографии (${defect.photos.length})`" @click="openGallery(defect.photos)">
              <v-img
                :src="latestPhoto(defect.photos).thumbnail_path || latestPhoto(defect.photos).file_path"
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
            </button>
            <span v-else class="text-caption text-grey">Нет фото</span>
          </td>
          <td v-if="canEdit || canDelete" class="text-right">
            <v-btn
              v-if="canEdit"
              aria-label="Редактировать дефект"
              icon="mdi-pencil"
              variant="text"
              size="x-small"
              color="primary"
              @click="$emit('edit', defect)"
            ></v-btn>
            <v-btn
              v-if="canDelete"
              aria-label="Удалить дефект"
              icon="mdi-delete"
              variant="text"
              size="x-small"
              color="error"
              @click="$emit('delete', defect)"
            ></v-btn>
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
  <button
    v-if="floating"
    type="button"
    class="defect-window-resize"
    aria-label="Изменить размер таблицы"
    title="Потяни, чтобы изменить размер"
    @pointerdown="startResize"
    @pointermove="moveResize"
    @lostpointercapture="stopResize"
    @keydown="resizeWithKeyboard"
  >
    <v-icon icon="mdi-resize-bottom-right" size="small" aria-hidden="true" />
  </button>
  </section>
  </Teleport>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue';
import PhotoGallery from '@/components/PhotoGallery.vue';

const props = defineProps({
  getDefects: {
    type: Function,
    required: true,
  },
  canEdit: Boolean,
  canAdd: Boolean,
  canDelete: Boolean,
});

const emit = defineEmits(['add', 'edit', 'delete', 'close']);

const isGalleryOpen = ref(false);
const galleryPhotos = ref([]);
const panel = ref(null);
const floating = ref(false);
const position = ref({ left: 0, top: 0 });
const dimensions = ref(null);
let drag = null;
let resize = null;
const floatingStyle = computed(() => floating.value ? {
  left: `${position.value.left}px`,
  top: `${position.value.top}px`,
  width: dimensions.value ? `${dimensions.value.width}px` : undefined,
  height: dimensions.value ? `${dimensions.value.height}px` : undefined,
} : undefined);

const placePanel = (left, top) => {
  if (!floating.value || !panel.value) return;
  position.value = {
    left: Math.max(0, Math.min(left, window.innerWidth - (dimensions.value?.width ?? panel.value.offsetWidth))),
    top: Math.max(0, Math.min(top, window.innerHeight - (dimensions.value?.height ?? panel.value.offsetHeight))),
  };
};

const keepPanelVisible = () => {
  if (floating.value && dimensions.value) {
    dimensions.value = {
      width: Math.min(dimensions.value.width, window.innerWidth),
      height: Math.min(dimensions.value.height, window.innerHeight),
    };
  }
  placePanel(position.value.left, position.value.top);
};
onMounted(() => window.addEventListener('resize', keepPanelVisible));
onUnmounted(() => window.removeEventListener('resize', keepPanelVisible));

const toggleFloating = async () => {
  if (floating.value) {
    floating.value = false;
    drag = null;
    resize = null;
    return;
  }
  const bounds = panel.value.getBoundingClientRect();
  position.value = { left: bounds.left, top: bounds.top };
  floating.value = true;
  await nextTick();
  keepPanelVisible();
};

const startDrag = event => {
  if (!floating.value || !event.isPrimary || event.button !== 0 || event.target.closest('button')) return;
  drag = {
    id: event.pointerId,
    x: event.clientX - position.value.left,
    y: event.clientY - position.value.top,
  };
  event.currentTarget.setPointerCapture(event.pointerId);
};

const moveDrag = event => {
  if (drag?.id === event.pointerId) placePanel(event.clientX - drag.x, event.clientY - drag.y);
};

const stopDrag = event => {
  if (drag?.id === event.pointerId) drag = null;
};

const resizePanel = (width, height) => {
  const availableWidth = window.innerWidth - position.value.left;
  const availableHeight = window.innerHeight - position.value.top;
  dimensions.value = {
    width: Math.min(Math.max(width, 320), availableWidth),
    height: Math.min(Math.max(height, 120), availableHeight),
  };
};

const startResize = event => {
  if (!event.isPrimary || event.button !== 0) return;
  resize = {
    id: event.pointerId,
    x: event.clientX - panel.value.offsetWidth,
    y: event.clientY - panel.value.offsetHeight,
  };
  event.currentTarget.setPointerCapture(event.pointerId);
};

const moveResize = event => {
  if (resize?.id === event.pointerId) {
    resizePanel(event.clientX - resize.x, event.clientY - resize.y);
  }
};

const stopResize = event => {
  if (resize?.id === event.pointerId) resize = null;
};

const resizeWithKeyboard = event => {
  const steps = { ArrowLeft: [-16, 0], ArrowRight: [16, 0], ArrowUp: [0, -16], ArrowDown: [0, 16] };
  const step = steps[event.key];
  if (!step) return;
  event.preventDefault();
  resizePanel(panel.value.offsetWidth + step[0], panel.value.offsetHeight + step[1]);
};

const defects = computed(() => props.getDefects());
const latestPhoto = photos => photos.reduce((latest, photo) => photo.id > latest.id ? photo : latest);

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
.defect-window--floating {
  position: fixed;
  width: min(48rem, 100vw);
  height: min(max(120px, 33dvh), 100dvh);
  z-index: 1500;
}

.defect-window--floating .defects-table-card {
  height: 100%;
  max-height: none;
  padding-bottom: 24px;
}

.defect-window--floating :deep(.v-table) {
  flex: 1 1 auto;
  min-height: 0;
}

.defect-window-resize {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 24px;
  height: 24px;
  cursor: nwse-resize;
  touch-action: none;
}

.defect-window--floating .defect-window-title {
  cursor: grab;
  touch-action: none;
  user-select: none;
}

.defect-window--floating .defect-window-title:active {
  cursor: grabbing;
}

.defects-table-card {
  max-height: 33vh;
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

<template>
  <div class="map-wrapper">
    <base-map @ready="handleMapReady">
    </base-map>
    <div v-if="mapLoading || mapMessage" class="map-status" aria-live="polite">
      <v-alert v-if="mapLoading" type="info" density="compact" variant="flat">
        Загрузка растений…
      </v-alert>
      <v-alert v-else :type="mapError ? 'error' : 'warning'" density="compact" variant="flat">
        {{ mapMessage }}
      </v-alert>
    </div>
    <div class="map-controls">
      <v-btn
        v-if="canUserAddContent"
        @click="toggleAddTreeMode"
        :color="isAddingTree ? 'grey' : 'primary'"
        icon
        title="Добавить растение"
      >
        <v-icon>mdi-plus</v-icon>
      </v-btn>
    </div>
  </div>
</template>


<script setup>
import "@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css";
import L from "leaflet";
import "leaflet.markercluster";
import "@geoman-io/leaflet-geoman-free";

import { useRoute } from "vue-router";
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { useTheme } from 'vuetify';

import BaseMap from "@/components/BaseMap.vue";
import CreateSectorForm from "@/components/CreateSectorForm.vue";
import TreeForm from "@/components/TreeForm.vue";
import TreeDetails from "@/components/TreeDetails.vue";

import { useAuthStore } from "@/stores/authStore";
import { useUiStore } from "@/stores/uiStore";
import { useMapStore } from "@/stores/mapStore";
import { useUserStore } from "@/stores/userStore";
import { useSectorStore } from "@/stores/sectorStore";
import { useTeamStore } from "@/stores/teamStore";
import { useTreeStore } from "@/stores/treeStore";

import { useSectorsMap } from "@/composables/useSectorsMap";
import { useMapLayout } from "@/composables/useMapLayout";
import { useStatusDisplay } from "@/composables/useStatusDisplay.js";
import { ROLES } from "@/constants/roles";
import { TREE_CONDITIONS } from "@/constants/tree_conditions.js";
import { SURVEY_STATUSES } from "@/constants/survey_statuses.js";
import { sectorService } from "@/services/sectorService";
import { treeService } from "@/services/treeService";
import { generateUniqueRandomColor } from "@/utils/colorGenerator";

const route = useRoute();
const authStore = useAuthStore();
const uiStore = useUiStore();
const mapStore = useMapStore();
const userStore = useUserStore();
const sectorStore = useSectorStore();
const teamStore = useTeamStore();
const treeStore = useTreeStore();
const theme = useTheme();
const { getTreeConditionColor } = useStatusDisplay();

const isAuthenticated = computed(() => authStore.isAuthenticated);

const { sectorsAsGeoJSON, refreshSectors, geoJsonStyle } = useSectorsMap();
const { panAndZoomTo } = useMapLayout();

let geoJsonLayer = null;
let treeMarkerLayer = null;
let currentlyEditingLayer = null;
let temporaryDrawingLayer = null;
const isDrawing = ref(false);
const isAddingTree = ref(false);
const mapTrees = ref([]);
const mapLoading = ref(false);
const mapMessage = ref("");
const mapError = ref(false);
const MAP_PAGE_SIZE = 100;
const MAP_MARKER_LIMIT = 500;
let mapLoadTimer = null;
let mapLoadController = null;
let mapLoadVersion = 0;
let originalGeometryString = null;

const handleMapReady = (map) => {
  mapStore.setMapInstance(map);
  map.on("moveend", scheduleMapLoad);
  scheduleMapLoad();
};

const scheduleMapLoad = () => {
  clearTimeout(mapLoadTimer);
  mapLoadController?.abort();
  const version = ++mapLoadVersion;
  mapLoadTimer = setTimeout(() => loadVisibleTrees(version), 200);
};

const loadVisibleTrees = async (version) => {
  const map = mapStore.mapInstance;
  if (!map) return;
  const view = map.getBounds();
  const crossesWorldEdge = view.getWest() < -180 || view.getEast() > 180;
  const bounds = {
    west: crossesWorldEdge ? -180 : Math.max(-180, view.getWest()),
    south: Math.max(-90, view.getSouth()),
    east: crossesWorldEdge ? 180 : Math.min(180, view.getEast()),
    north: Math.min(90, view.getNorth()),
  };
  const controller = new AbortController();
  mapLoadController = controller;
  mapLoading.value = true;
  mapMessage.value = "";
  mapError.value = false;
  mapTrees.value = [];
  try {
    const trees = [];
    let hasMore = true;
    while (trees.length < MAP_MARKER_LIMIT && hasMore) {
      const response = await treeService.getMapTrees(
        bounds, trees.length, MAP_PAGE_SIZE, controller.signal
      );
      trees.push(...response.data);
      hasMore = response.data.length === MAP_PAGE_SIZE;
    }
    if (hasMore) {
      const nextPage = await treeService.getMapTrees(
        bounds, trees.length, 1, controller.signal
      );
      hasMore = nextPage.data.length > 0;
    }
    if (version !== mapLoadVersion) return;
    mapTrees.value = trees;
    if (hasMore) {
      mapMessage.value = `Показаны первые ${MAP_MARKER_LIMIT} растений. Приблизьте карту, чтобы увидеть остальные.`;
    }
  } catch (error) {
    if (controller.signal.aborted || version !== mapLoadVersion) return;
    console.error("Ошибка загрузки растений на карте:", error);
    mapError.value = true;
    mapMessage.value = "Не удалось загрузить растения. Переместите карту, чтобы повторить.";
  } finally {
    if (version === mapLoadVersion) mapLoading.value = false;
  }
};

const canUserAddContent = computed(() => {
  const userRole = authStore.userRole;
  return userRole === ROLES.ADMIN || userRole === ROLES.CURATOR || userRole === ROLES.VOLUNTEER;
});

const isManagementMode = computed(() => {
  const userRole = authStore.userRole;
  const routeName = route.name;
  return (
    routeName === "Sectors" &&
    (userRole === ROLES.ADMIN || userRole === ROLES.CURATOR)
  );
});

const currentUserId = computed(() => authStore.currentUser?.id);
const isCurrentUserAdmin = computed(() => authStore.userRole === ROLES.ADMIN);

const dynamicStyle = computed(() => {
  const fillOpacity = isManagementMode.value ? 0.8 : 0.3;
  return (feature) => ({
    ...geoJsonStyle(feature),
    fillOpacity: fillOpacity,
  });
});

const onDrawStart = () => (isDrawing.value = true);
const onDrawEnd = () => (isDrawing.value = false);

const toggleManagementFeatures = (enable) => {
  if (!mapStore.mapInstance || !mapStore.mapInstance.pm) return; 
  
  if (enable) {
    mapStore.mapInstance.pm.setLang("ru");
    mapStore.mapInstance.pm.addControls({
      position: "topleft",
      drawPolygon: { allowIntersection: false },
      removalMode: false,
      drawMarker: false,
      drawCircleMarker: false,
      drawPolyline: false,
      drawRectangle: false,
      drawCircle: false,
      drawText: false,
      editMode: false,
      dragMode: false,
      cutPolygon: false,
      rotateMode: false,
    });
    mapStore.mapInstance.on("pm:drawstart", onDrawStart);
    mapStore.mapInstance.on("pm:drawend", onDrawEnd);
    mapStore.mapInstance.on("pm:create", onCreate);
  } else {
    mapStore.mapInstance.pm.removeControls();
    mapStore.mapInstance.off("pm:drawstart", onDrawStart);
    mapStore.mapInstance.off("pm:drawend", onDrawEnd);
    mapStore.mapInstance.off("pm:create", onCreate);
    if (currentlyEditingLayer) {
      currentlyEditingLayer.pm.disable();
      currentlyEditingLayer = null;
    }
  }
};

const onMapClickForTree = (e) => {
  const sectorId = e.target.feature.properties.id;
  const props = {
    initialData: { lat: e.latlng.lat, lng: e.latlng.lng },
    onSave: (treeData) => {
      const payload = {
        ...treeData,
        sector_id: sectorId,
      };
      treeStore.createTree(payload);
    },
  };
  uiStore.openPanel(TreeForm, "Новое растение", props);
  toggleAddTreeMode();
};

const toggleAddTreeMode = () => {
  isAddingTree.value = !isAddingTree.value;
  const map = mapStore.mapInstance;
  if (!map) return;

  if (isAddingTree.value) {
    L.DomUtil.addClass(map.getContainer(), 'crosshair-cursor');
  } else {
    L.DomUtil.removeClass(map.getContainer(), 'crosshair-cursor');
  }
};

const handleTreeClick = async (tree) => {
  const fullTree = await treeStore._refetchTree(tree.id, false);
  if (fullTree) {
    uiStore.openPanel(TreeDetails, 'Информация о растении', { tree: fullTree });
  }
};

const lightenColor = (hex, percent) => {
  hex = hex.replace(/^#/, '');
  const r = parseInt(hex.substring(0, 2), 16);
  const g = parseInt(hex.substring(2, 4), 16);
  const b = parseInt(hex.substring(4, 6), 16);

  const newR = Math.min(255, r + (255 - r) * (percent / 100));
  const newG = Math.min(255, g + (255 - g) * (percent / 100));
  const newB = Math.min(255, b + (255 - b) * (percent / 100));

  return `#${Math.round(newR).toString(16).padStart(2, '0')}${Math.round(newG).toString(16).padStart(2, '0')}${Math.round(newB).toString(16).padStart(2, '0')}`;
};

const getLatestApprovedSurvey = (surveys) => {
  if (!surveys || surveys.length === 0) {
    return null;
  }
  const approvedSurveys = surveys.filter(s => s.survey_status === SURVEY_STATUSES.APPROVED);
  if (approvedSurveys.length === 0) {
    return null;
  }
  return approvedSurveys.sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
};



const createColoredMarkerIcon = (color, isApproved = false) => {
  const strokeColor = isApproved ? lightenColor(color, 60) : '#FFFFFF';
  const centerDotColor = isApproved ? color : '#FFFFFF';

  const markerHtml = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="32" height="32">
    <circle cx="12" cy="12" r="6" fill="${color}" stroke="${strokeColor}" stroke-width="1.5"/>
    <circle cx="12" cy="12" r="2" fill="${centerDotColor}"/>
  </svg>`;

  return L.icon({
    iconUrl: 'data:image/svg+xml;base64,' + btoa(markerHtml),
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -32],
  });
};

watch(() => mapStore.mapInstance, (newMapInstance) => {
    if (newMapInstance && !geoJsonLayer) {
      geoJsonLayer = L.geoJSON(null, {
        style: dynamicStyle.value,
        onEachFeature: onEachFeature,
      }).addTo(newMapInstance);
      
      watch(() => sectorStore.getSectors, (newSectors) => {
        if (geoJsonLayer) {
            geoJsonLayer.clearLayers();
            if (newSectors && newSectors.length > 0) {
                const geoJsonData = sectorsAsGeoJSON.value;
                geoJsonLayer.addData(geoJsonData);
                geoJsonLayer.setStyle(dynamicStyle.value);
            }
        }
      }, { immediate: true });

      toggleManagementFeatures(isManagementMode.value);

      if (!treeMarkerLayer) {
        treeMarkerLayer = L.markerClusterGroup({
          disableClusteringAtZoom: newMapInstance.getMaxZoom(),
        }).addTo(newMapInstance);
        watch(mapTrees, (newTrees) => {
          if (treeMarkerLayer) {
            treeMarkerLayer.clearLayers();
            newTrees.forEach(tree => {
              const isApproved = tree.latest_survey_status === SURVEY_STATUSES.APPROVED;
              let color;
              if (tree.is_emergency) {
                color = '#E53935';
              } else {
                color = getTreeConditionColor(tree.condition);
              }
              const icon = createColoredMarkerIcon(color, isApproved);
              const marker = L.marker(tree.location.coordinates.slice().reverse(), { icon });
              marker.on('click', async () => {
                if (isAuthenticated.value) {
                  await handleTreeClick(tree);
                  return;
                }
                const content = document.createElement('div');
                content.textContent = 'Загрузка данных растения…';
                marker.bindPopup(content).openPopup();
                try {
                  const response = await treeService.getTreeById(tree.id);
                  const fullTree = response.data;
                  const latestApprovedSurvey = getLatestApprovedSurvey(fullTree.surveys);
                  content.replaceChildren();
                  const title = document.createElement('strong');
                  title.textContent = fullTree.species;
                  content.append(title, document.createElement('br'));
                  content.append(document.createTextNode(`Состояние: ${fullTree.condition || 'не указано'}`));
                  const detail = document.createElement('p');
                  if (latestApprovedSurvey) {
                    detail.textContent = `Последнее одобренное обследование: ${new Date(latestApprovedSurvey.created_at).toLocaleDateString()}, автор: ${latestApprovedSurvey.author?.fullname || 'не указан'}, дефектов: ${latestApprovedSurvey.survey_defects?.length || 0}`;
                  } else {
                    detail.textContent = 'Одобренных обследований нет.';
                  }
                  content.append(detail);
                  marker.getPopup()?.update();
                } catch (error) {
                  content.textContent = 'Не удалось загрузить данные растения.';
                  marker.getPopup()?.update();
                }
              });
              treeMarkerLayer.addLayer(marker);
            });
          }
        }, { immediate: true, deep: true });
      }
    }
  },
  { immediate: true }
);

watch(isManagementMode, (newValue) => {
  toggleManagementFeatures(newValue);
  if (!newValue && isAddingTree.value) {
    toggleAddTreeMode();
  }
});

watch(() => treeStore.mapRevision, () => {
  if (mapStore.mapInstance) scheduleMapLoad();
});

watch(dynamicStyle, (newStyleFunction) => {
  if (geoJsonLayer) {
    geoJsonLayer.setStyle(newStyleFunction);
  }
});

watch(() => uiStore.isPanelOpen, async (isOpen, wasOpen) => {
   if (wasOpen && !isOpen) {
    if (currentlyEditingLayer) {
      currentlyEditingLayer.pm.disable();
      currentlyEditingLayer = null;
      originalGeometryString = null;
    }
    if (temporaryDrawingLayer) {
      mapStore.mapInstance.removeLayer(temporaryDrawingLayer);
      temporaryDrawingLayer = null;
    }
    await refreshSectors();

    if (geoJsonLayer && geoJsonLayer.getBounds().isValid()) {
      const allSectorsBounds = geoJsonLayer.getBounds();
      panAndZoomTo(allSectorsBounds);
    }
  }
});

const onEachFeature = (feature, layer) => {
  const props = feature.properties;
  if (props && props.name) {
    let popupContent = `<b>${props.name}</b>`;
    if (props.curator) {
      popupContent += `<br>Куратор: ${props.curator.fullname}`;
    }
    if (props.team) {
      popupContent += `<br>Команда: ${props.team.name}`;
    }
    layer.bindPopup(popupContent);
  }
  layer.on("click", (e) => {
    if (isAddingTree.value) {
      L.DomEvent.stopPropagation(e);
      onMapClickForTree(e);
      return;
    }

    if (!isManagementMode.value) return;
    L.DomEvent.stopPropagation(e);
    handleLayerClick(e.target);
  });
};

const handleLayerClick = (layer) => {
  if (
    isDrawing.value ||
    layer === currentlyEditingLayer
  ) {
    return;
  }
  
  const sectorProps = layer.feature.properties;
  if (!isCurrentUserAdmin.value && sectorProps.curator.id !== currentUserId.value) {
    return;
  }

  const geometryIsDirty = 
    currentlyEditingLayer &&
    JSON.stringify(currentlyEditingLayer.toGeoJSON().geometry) !== 
      originalGeometryString;

  if (uiStore.isFormDirty || geometryIsDirty) {
    uiStore.showConfirmDialog({
      title: "Несохраненные изменения",
      text: "Вы уверены? Все несохраненные данные будут потеряны.",
      onConfirm: () => {
        if (geometryIsDirty) {
          const originalGeometry = JSON.parse(originalGeometryString);
          const originalLatLngs = originalGeometry.coordinates[0].map((p) => [p[1],p[0]]);
          currentlyEditingLayer.setLatLngs(originalLatLngs);
        }
        startEditing(layer);
      },
    });
  } else {
    startEditing(layer);
  }
};

const handleDelete = (sectorToDelete) => {
  uiStore.showConfirmDialog({
    title: "Подтвердите удаление",
    text: `Вы уверены, что хотите удалить участок \"${sectorToDelete.name}\"?`,
    onConfirm: async () => {
      try {
        await sectorService.deleteSector(sectorToDelete.id);
        uiStore.closePanel();
        await refreshSectors();
      } catch (error) {
        const errorDetail = error.response?.data?.detail || error.message;
        uiStore.showInfoDialog(
          `Участок \"${sectorToDelete.name}\" не был удален`,
          errorDetail
        );
      }
    },
  });
};

const startEditing = (layer) => {
  if (currentlyEditingLayer) {
    currentlyEditingLayer.pm.disable();
  }
  currentlyEditingLayer = layer;
  originalGeometryString = JSON.stringify(layer.toGeoJSON().geometry);
  
  const sectorData = layer.feature.properties;
  const existingColors = sectorStore.getSectors
    .filter(s => s.id !== sectorData.id)
    .map(s => s.color);

  const props = {
    sectorData,
    curators: userStore.getCurators,
    teams: teamStore.getTeams,
    showCuratorSelection: isCurrentUserAdmin.value,
    canDelete: isCurrentUserAdmin.value,
    preselectedCuratorId: currentUserId.value,
    onSave: handleSave,
    onDelete: handleDelete,
    existingColors,
  };
  
  uiStore.openPanel(CreateSectorForm, "Редактирование участка", props);
  
  setTimeout(() => {
    panAndZoomTo(currentlyEditingLayer.getBounds());
  }, 300);
  layer.pm.enable({ allowSelfIntersection: false });
};

const onCreate = (e) => {
  temporaryDrawingLayer = e.layer;
  
  const existingColors = sectorsAsGeoJSON.value.features.map(f => f.properties.color);
  const themeColors = [
    theme.global.current.value.colors.primary,
    theme.global.current.value.colors.secondary,
  ];
  const newColor = generateUniqueRandomColor(existingColors, themeColors);
  
  const props = {
    geometry: e.layer.toGeoJSON().geometry,
    curators: userStore.getCurators,
    teams: teamStore.getTeams,
    showCuratorSelection: isCurrentUserAdmin.value,
    preselectedCuratorId: currentUserId.value,
    initialColor: newColor,
    onSave: handleSave,
    existingColors,
  };
  uiStore.openPanel(CreateSectorForm, "Создание участка", props);
  setTimeout(() => {
    panAndZoomTo(e.layer.getBounds());
  }, 300);
};

const handleSave = async (data) => {
  const isUpdating = !!data.id;
  let payload = { ...data };
  if (isUpdating) {
    payload.geometry = currentlyEditingLayer.toGeoJSON().geometry;
  }
  try {
    if (isUpdating) {
      await sectorService.updateSector(payload.id, payload);
    } else {
      await sectorService.createSector(payload);
    }
    if (temporaryDrawingLayer) {
      mapStore.mapInstance.removeLayer(temporaryDrawingLayer);
      temporaryDrawingLayer = null;
    }
    originalGeometryString = null;
    await refreshSectors();
    await teamStore.refreshTeams();
    uiStore.closePanel();
  } catch (error) {
    const errorDetail =
      error.response?.data?.detail ||
      JSON.stringify(error.response?.data) ||
      error.message;
    uiStore.showInfoDialog(
      "Ошибка сохранения",
      `Не удалось сохранить участок. ${errorDetail}`
    );
  }
};

onMounted(() => {
  sectorStore.fetchSectors();
});

onUnmounted(() => {
  clearTimeout(mapLoadTimer);
  mapLoadVersion++;
  mapLoadController?.abort();
  mapStore.mapInstance?.off("moveend", scheduleMapLoad);
  mapStore.setMapInstance(null);
  geoJsonLayer = null;
  treeMarkerLayer = null;
});
</script>

<style scoped>
.map-wrapper {
  position: relative;
  height: 100%;
  width: 100%;
}

.map-controls {
  position: absolute;
  bottom: 40px;
  left: 10px;
  z-index: 1000; 
}

.map-status {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 1000;
  max-width: min(420px, calc(100% - 80px));
}

:deep(.crosshair-cursor) {
  cursor: crosshair !important;
}
</style>

<template>
  <div class="map-wrapper">
    <base-map @ready="handleMapReady">
    </base-map>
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
let originalGeometryString = null;

const handleMapReady = (map) => {
  mapStore.setMapInstance(map);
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

const handleTreeClick = (tree) => {
  const props = { tree };
  uiStore.openPanel(TreeDetails, 'Информация о растении', props);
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

const getLatestSurvey = (surveys) => {
  if (!surveys || surveys.length === 0) {
    return null;
  }
  return [...surveys].sort((a, b) => new Date(b.created_at) - new Date(a.created_at))[0];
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
        treeMarkerLayer = L.markerClusterGroup().addTo(newMapInstance);
        watch(() => treeStore.getTrees, (newTrees) => {
          if (treeMarkerLayer) {
            treeMarkerLayer.clearLayers();
            newTrees.forEach(tree => {
              const latestSurvey = getLatestSurvey(tree.surveys);
              const isApproved = latestSurvey && latestSurvey.survey_status === SURVEY_STATUSES.APPROVED;
              let color;
              if (tree.is_emergency) {
                color = '#E53935';
              } else {
                color = getTreeConditionColor(tree.condition);
              }
              const icon = createColoredMarkerIcon(color, isApproved);
              const marker = L.marker(tree.location.coordinates.slice().reverse(), { icon });
              if (isAuthenticated.value) {
                marker.on('click', () => handleTreeClick(tree));
              } else {
                const latestApprovedSurvey = getLatestApprovedSurvey(tree.surveys);
                let popupContent = `<b>${tree.species}</b><br>Состояние: ${tree.condition || 'не указано'}`;

                if (latestApprovedSurvey) {
                    popupContent += `<hr><b>Последнее обследование:</b><br>
                        Дата: ${new Date(latestApprovedSurvey.created_at).toLocaleDateString()}<br>
                        Обновлено: ${new Date(latestApprovedSurvey.updated_at).toLocaleDateString()}<br>
                        Автор: ${latestApprovedSurvey.author?.fullname || 'не указан'}<br>
                        Дефектов: ${latestApprovedSurvey.survey_defects?.length || 0}`;
                } else {
                    popupContent += `<br><br><i>Одобренных обследований нет.</i>`;
                }
                marker.bindPopup(popupContent);
              }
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
  treeStore.fetchTrees();
});

onUnmounted(() => {
  mapStore.setMapInstance(null);
  geoJsonLayer = null;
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

:deep(.crosshair-cursor) {
  cursor: crosshair !important;
}
</style>

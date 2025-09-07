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
import "@geoman-io/leaflet-geoman-free";

import { useRoute } from "vue-router";
import { ref, computed, watch, onMounted, onUnmounted } from "vue";
import { useTheme } from 'vuetify';

import BaseMap from "@/components/BaseMap.vue";
import CreateSectorForm from "@/components/CreateSectorForm.vue";
import TreeForm from "@/components/TreeForm.vue";

import { useAuthStore } from "@/stores/authStore";
import { useUiStore } from "@/stores/uiStore";
import { useMapStore } from "@/stores/mapStore";
import { useUserStore } from "@/stores/userStore";
import { useSectorStore } from "@/stores/sectorStore";
import { useTeamStore } from "@/stores/teamStore";
import { useTreeStore } from "@/stores/treeStore";

import { useSectorsMap } from "@/composables/useSectorsMap";
import { useMapLayout } from "@/composables/useMapLayout";
import { ROLES } from "@/constants/roles";
import { TREE_CONDITIONS } from "@/constants/tree_conditions.js";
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

const handleTreeEdit = (tree) => {
    mapStore.mapInstance.closePopup();
    const props = {
      initialData: tree,
      onSave: (treeData) => treeStore.updateTree(treeData),
    };
    uiStore.openPanel(TreeForm, "Редактирование растения", props);
};

const createTreePopupContent = (tree) => {
    const container = L.DomUtil.create('div');
    container.innerHTML = `<b>${tree.species}</b><br>${tree.description || ''}`;

    const userRole = authStore.userRole;
    const currentUserId = authStore.currentUser?.id;
    
    const sector = sectorStore.getSectors.find(s => s.id === tree.sector_id);
    const isCurator = sector && sector.curator.id === currentUserId;
    const isAdmin = userRole === ROLES.ADMIN;
    const isCreator = tree.author?.id === currentUserId;

    const canEdit = isAdmin || isCurator || isCreator;

    if (canEdit) {
        const buttonContainer = L.DomUtil.create('div', 'mt-2 text-right', container);
        const editIcon = L.DomUtil.create('i', 'mdi mdi-pencil', buttonContainer);
        editIcon.title = 'Редактировать';
        editIcon.style.fontSize = '20px';
        editIcon.style.cursor = 'pointer';
        editIcon.style.color = theme.global.current.value.colors.primary;

        L.DomEvent.on(editIcon, 'click', (e) => {
            L.DomEvent.stop(e);
            handleTreeEdit(tree);
        });
    }

    return container;
};

const getTreeMarkerColor = (tree) => {
    if (tree.is_emergency) {
        return '#E53935'; // Red
    }

    switch (tree.condition) {
        case TREE_CONDITIONS.HEALTHY:
            return '#4CAF50'; // Green
        case TREE_CONDITIONS.WEAKENED:
            return '#AFB42B'; // Lime
        case TREE_CONDITIONS.OPPRESSED:
            return '#FFEB3B'; // Yellow
        case TREE_CONDITIONS.DRYING:
            return '#FB8C00'; // Orange
        case TREE_CONDITIONS.DEAD:
            return '#A1887F'; // Light Brown
        case TREE_CONDITIONS.REMOVED:
            return '#9E9E9E'; // Grey
        default:
            return '#009688'; // Default Teal (theme primary)
    }
};

const createColoredMarkerIcon = (color) => {
  const markerHtml = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="32" height="32">
    <path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z" fill="${color}" stroke="#fff" stroke-width="1"/>
    <circle cx="12" cy="9" r="2.5" fill="#fff"/>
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
        treeMarkerLayer = L.layerGroup().addTo(newMapInstance);
        watch(() => treeStore.getTrees, (newTrees) => {
          if (treeMarkerLayer) {
            treeMarkerLayer.clearLayers();
            newTrees.forEach(tree => {
              const color = getTreeMarkerColor(tree);
              const icon = createColoredMarkerIcon(color);
              const marker = L.marker(tree.location.coordinates.slice().reverse(), { icon });
              marker.bindPopup(() => createTreePopupContent(tree));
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

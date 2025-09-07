<template>
  <v-form ref="form" @submit.prevent="save">
    <v-container>
      <v-row>
        <v-col cols="12">
          <v-text-field
            v-model="formData.planting"
            label="Вид насаждений"
            :rules="[rules.required]"
            density="compact"
            hide-details="auto"
            variant="outlined"
            required
          ></v-text-field>
        </v-col>
        <v-col cols="12">
          <v-text-field
            v-model="formData.species"
            label="Порода"
            :rules="[rules.required]"
            density="compact"
            hide-details="auto"
            variant="outlined"
            required
          ></v-text-field>
        </v-col>
        <v-col cols="12">
          <v-textarea
            v-model="formData.description"
            label="Описание"
            density="compact"
            hide-details="auto"
            variant="outlined"
          ></v-textarea>
        </v-col>
        <v-col cols="6">
          <v-text-field
            v-model.number="lat"
            label="Широта"
            :rules="[rules.required, rules.isNumber]"
            density="compact"
            hide-details="auto"
            variant="outlined"
            required
          ></v-text-field>
        </v-col>
        <v-col cols="6">
          <v-text-field
            v-model.number="lng"
            label="Долгота"
            :rules="[rules.required, rules.isNumber]"
            density="compact"
            hide-details="auto"
            variant="outlined"
            required
          ></v-text-field>
        </v-col>
        <v-col cols="6">
          <v-text-field
            v-model.number="formData.azimuth"
            label="Азимут"
            :rules="[rules.isNumber]"
            density="compact"
            hide-details="auto"
            variant="outlined"
          ></v-text-field>
        </v-col>
        <v-col cols="6">
          <v-text-field
            v-model.number="formData.distance"
            label="Расстояние, м"
            :rules="[rules.isNumber]"
            density="compact"
            hide-details="auto"
            variant="outlined"
          ></v-text-field>
        </v-col>
        <v-col cols="12">
            <v-checkbox
                v-model="formData.is_emergency"
                label="Потенциально опасное"
                density="compact"
                hide-details="auto"
            ></v-checkbox>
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

const props = defineProps({
  initialData: { type: Object, required: true },
  onSave: { type: Function, required: true },
});

const uiStore = useUiStore();
const form = ref(null);

const formData = reactive({
  id: null,
  planting: '',
  species: '',
  description: '',
  location: {
    type: 'Point',
    coordinates: [0, 0],
  },
  azimuth: null,
  distance: null,
  is_emergency: false,
});

const lat = computed({
  get: () => formData.location.coordinates[1],
  set: (val) => { formData.location.coordinates[1] = parseFloat(val) || 0; },
});

const lng = computed({
  get: () => formData.location.coordinates[0],
  set: (val) => { formData.location.coordinates[0] = parseFloat(val) || 0; },
});

const rules = {
  required: (v) => !!v || 'Поле обязательно',
  isNumber: (v) => !v || (!isNaN(parseFloat(v)) && isFinite(v)) || 'Значение должно быть числом',
};

watch(() => props.initialData, (data) => {
  if (data && data.id) { // Editing existing tree
    formData.id = data.id;
    formData.planting = data.planting;
    formData.species = data.species;
    formData.description = data.description;
    formData.azimuth = data.azimuth;
    formData.distance = data.distance;
    formData.is_emergency = data.is_emergency;
    formData.location = data.location;
  } else { // Creating new tree or resetting
    formData.id = null;
    formData.planting = '';
    formData.species = '';
    formData.description = '';
    formData.azimuth = null;
    formData.distance = null;
    formData.is_emergency = false;
    formData.location = { type: 'Point', coordinates: [data?.lng || 0, data?.lat || 0] };
  }
}, { immediate: true, deep: true });

const cancel = () => {
  uiStore.closePanel();
};

const save = async () => {
  const { valid } = await form.value.validate();
  if (!valid) return;

  props.onSave(formData);
};
</script>

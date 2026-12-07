import api from './api';

export const surveyDefectService = {
  createDefect(defectData) {
    return api.post('/survey_defects/', defectData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  updateDefect(defectId, defectData) {
    return api.patch(`/survey_defects/${defectId}/`, defectData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  deleteDefect(defectId) {
    return api.delete(`/survey_defects/${defectId}/`);
  },

  getDefectById(defectId) {
    return api.get(`/survey_defects/${defectId}/`);
  },
};

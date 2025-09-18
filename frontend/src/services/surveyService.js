import api from './api';

export const surveyService = {
  createSurvey(surveyData) {
    return api.post('/surveys/', surveyData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  getSurveysByTreeId(treeId) {
    return api.get(`/trees/${treeId}/surveys/`);
  },

  updateSurvey(surveyId, surveyData) {
    return api.patch(`/surveys/${surveyId}/`, surveyData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  deleteSurvey(surveyId) {
    return api.delete(`/surveys/${surveyId}/`);
  },

  removePhoto(photoId) {
    return api.delete(`/photos/${photoId}/`);
  },
};

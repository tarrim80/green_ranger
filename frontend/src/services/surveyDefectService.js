import api from './api';

export const surveyDefectService = {
  createDefect(surveyId, defectData, status) {
    return api.postForm(`/surveys/${surveyId}/defects`, defectData, {
      params: { defect_status: status },
    });
  },

  async updateDefect(defectId, { description, defect_status, files }) {
    await api.patch(`/defects/${defectId}`, { description, defect_status });
    if (files.length) {
      const photos = new FormData();
      files.forEach(file => photos.append('files', file));
      await api.postForm(`/defects/${defectId}/photos`, photos);
    }
  },

  deleteDefect(defectId) {
    return api.delete(`/defects/${defectId}`);
  },

  getDefectById(defectId) {
    return api.get(`/defects/${defectId}`);
  },
};

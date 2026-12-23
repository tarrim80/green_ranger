import apiClient from "./api";

export const treeService = {
  getTrees(params = {}) {
    return apiClient.get("/trees/", { params });
  },
  getMapTrees(bounds, skip = 0, limit = 100, signal) {
    return apiClient.get("/trees/map", {
      params: { ...bounds, skip, limit },
      signal,
    });
  },
  getTreeById(id) {
    return apiClient.get(`/trees/${id}/`);
  },
  createTree(treeData) {
    return apiClient.post("/trees/", treeData);
  },
  updateTree(id, treeData) {
    return apiClient.patch(`/trees/${id}/`, treeData);
  },
};

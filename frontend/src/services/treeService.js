import apiClient from "./api";

export const treeService = {
  getTrees() {
    return apiClient.get("/trees/");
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

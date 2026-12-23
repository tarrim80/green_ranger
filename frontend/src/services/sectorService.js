import apiClient from "./api";

export const sectorService = {
  getSectors(params = {}) {
    return apiClient.get("/sectors/", { params });
  },
  createSector(sectorData) {
    return apiClient.post("/sectors/", sectorData);
  },
  updateSector(id, sectorData) {
    return apiClient.patch(`/sectors/${id}`, sectorData);
  },
  deleteSector(id) {
    return apiClient.delete(`/sectors/${id}`);
  },
};

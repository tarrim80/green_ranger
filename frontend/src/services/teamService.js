import apiClient from "./api";

export const teamService = {
  getTeams(params = {}) {
    return apiClient.get("/teams/", { params });
  },
  createTeam(teamData) {
    return apiClient.post("/teams/", teamData);
  },
  updateTeam(id, teamData) {
    return apiClient.patch(`/teams/${id}`, teamData);
  },
  deleteTeam(id) {
    return apiClient.delete(`/teams/${id}`);
  },
};

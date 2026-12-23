import { defineStore } from "pinia";
import { teamService } from "@/services/teamService";
import { loadAllPages } from "@/services/pagination";

export const useTeamStore = defineStore("team", {
  state: () => ({
    teams: [],
    loading: false,
  }),
  getters: {
    getTeams: (state) => state.teams,
  },
  actions: {
    async fetchTeams() {
      if (this.teams.length > 0) {
        return;
      }
      this.loading = true;
      try {
        this.teams = await loadAllPages((params) =>
          teamService.getTeams(params)
        );
      } catch (error) {
        console.error("Ошибка при загрузке команд:", error);
      } finally {
        this.loading = false;
      }
    },
    async refreshTeams() {
      this.loading = true;
      try {
        this.teams = await loadAllPages((params) =>
          teamService.getTeams(params)
        );
      } catch (error) {
        console.error("Ошибка при обновлении команд:", error);
      } finally {
        this.loading = false;
      }
    },
    async createTeam(teamData) {
      this.loading = true;
      try {
        await teamService.createTeam(teamData);
        await this.refreshTeams();
      } catch (error) {
        console.error("Ошибка при создании команды:", error);
        throw error;
      } finally {
        this.loading = false;
      }
    },
    async updateTeam(teamData) {
      this.loading = true;
      try {
        await teamService.updateTeam(teamData.id, teamData);
        await this.refreshTeams();
      } catch (error) {
        console.error("Ошибка при обновлении команды:", error);
        throw error;
      } finally {
        this.loading = false;
      }
    },
    async deleteTeam(teamId) {
      this.loading = true;
      try {
        await teamService.deleteTeam(teamId);
        await this.refreshTeams();
      } catch (error) {
        console.error("Ошибка при удалении команды:", error);
        throw error;
      } finally {
        this.loading = false;
      }
    },
    clearTeams() {
      this.teams = [];
    },
  },
});

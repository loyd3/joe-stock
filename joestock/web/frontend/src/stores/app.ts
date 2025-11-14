import { defineStore } from 'pinia';

interface AppState {
  initialized: boolean;
}

export const useAppStore = defineStore('app', {
  state: (): AppState => ({
    initialized: false
  }),
  actions: {
    markInitialized() {
      this.initialized = true;
    }
  }
});


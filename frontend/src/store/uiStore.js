import { create } from 'zustand'

/**
 * UI store using Zustand
 */
export const useUIStore = create((set) => ({
  isDarkMode: localStorage.getItem('darkMode') === 'true',
  sidebarOpen: true,
  modalOpen: null,
  toast: null,

  toggleDarkMode: () => set((state) => {
    const newMode = !state.isDarkMode
    localStorage.setItem('darkMode', String(newMode))
    return { isDarkMode: newMode }
  }),
  
  toggleSidebar: () => set((state) => ({ 
    sidebarOpen: !state.sidebarOpen 
  })),
  
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  
  openModal: (modalName) => set({ modalOpen: modalName }),
  
  closeModal: () => set({ modalOpen: null }),
  
  showToast: (message, type = 'info', duration = 3000) => {
    set({ toast: { message, type, duration } })
    setTimeout(() => set({ toast: null }), duration)
  },
  
  hideToast: () => set({ toast: null })
}))

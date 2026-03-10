import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

/**
 * Service for handling file uploads
 */
export const uploadService = {
    /**
     * Upload a file to the backend
     * @param {File} file - The file object to upload
     * @returns {Promise<Object>} - The upload response metadata
     */
    uploadFile: async (file) => {
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await axios.post(`${API_BASE_URL}/upload/`, formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
            });
            return response.data;
        } catch (error) {
            console.error('File upload failed:', error);
            throw error;
        }
    },
};

export default uploadService;

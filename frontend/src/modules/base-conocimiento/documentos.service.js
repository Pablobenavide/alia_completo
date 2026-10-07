import apiClient from '../../services/apiClient';

export const cargarDocumentoInterno = async (file, metadata) => {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('department_code', metadata.department_code);
  formData.append('ticket_type', metadata.ticket_type);
  formData.append('id_organizacion', metadata.id_organizacion);
  if (metadata.descripcion) {
    formData.append('descripcion', metadata.descripcion);
  }

  const response = await apiClient.post('/conocimiento/organizacion/documento/cargar', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const listarDocumentosOrganizacion = async (idOrganizacion) => {
  const response = await apiClient.get(`/conocimiento/organizacion/${idOrganizacion}/documentos`);
  return response.data;
};

export const eliminarDocumentoOrganizacion = async (idOrganizacion, nombreArchivo) => {
  const response = await apiClient.delete(`/conocimiento/organizacion/${idOrganizacion}/documento/${nombreArchivo}`);
  return response.data;
};

export const obtenerEstadisticas = async (idOrganizacion) => {
  const response = await apiClient.get(`/conocimiento/organizacion/${idOrganizacion}/estadisticas`);
  return response.data;
};

export const crearPlantilla = async (plantilla) => {
  const response = await apiClient.post('/plantillas/', plantilla);
  return response.data;
};

export const listarPlantillas = async (idOrganizacion) => {
  const response = await apiClient.get(`/plantillas/organizacion/${idOrganizacion}`);
  return response.data;
};

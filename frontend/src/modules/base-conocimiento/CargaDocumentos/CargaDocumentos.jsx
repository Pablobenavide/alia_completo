import React, { useState } from 'react';
import { cargarDocumentoInterno } from '../documentos.service';
import Button from '../../../components/Button'; // Assuming basic components exist

const CargaDocumentos = ({ idOrganizacion }) => {
  const [file, setFile] = useState(null);
  const [metadata, setMetadata] = useState({
    department_code: 'SIC-PC', // Default example
    ticket_type: 'peticion',
    descripcion: ''
  });
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState(null);

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      // Validate extensions
      const validExtensions = ['.txt', '.pdf', '.docx', '.pptx'];
      const fileExt = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
      
      if (!validExtensions.includes(fileExt)) {
        setMessage({ type: 'error', text: `Formato no soportado. Debe ser: ${validExtensions.join(', ')}` });
        setFile(null);
      } else {
        setFile(selectedFile);
        setMessage(null);
      }
    }
  };

  const handleMetadataChange = (e) => {
    const { name, value } = e.target;
    setMetadata(prev => ({ ...prev, [name]: value }));
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setMessage({ type: 'error', text: 'Por favor, selecciona un archivo válido.' });
      return;
    }

    setLoading(true);
    setMessage(null);

    try {
      // Here we assume idOrganizacion is passed as a prop from the logged-in Maestro user context
      const orgId = idOrganizacion || 'org-temporal-id'; 
      
      const payload = {
        ...metadata,
        id_organizacion: orgId
      };

      const result = await cargarDocumentoInterno(file, payload);
      setMessage({ type: 'success', text: result.message || 'Documento cargado correctamente en la base vectorial.' });
      setFile(null); // Reset after successful upload
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || 'Error al cargar el documento.';
      setMessage({ type: 'error', text: errorMsg });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="carga-documentos-container" style={{ padding: '20px', maxWidth: '600px', margin: '0 auto' }}>
      <h2>Carga de Documentación Interna</h2>
      <p>
        Sube manuales, políticas y procedimientos de tu organización. 
        El motor RAG procesará estos documentos (TXT, Word, PDF, Diapositivas) para responder PQRs 
        aislando la información de tu empresa.
      </p>

      {message && (
        <div style={{ padding: '10px', marginBottom: '15px', borderRadius: '5px', backgroundColor: message.type === 'error' ? '#f8d7da' : '#d4edda', color: message.type === 'error' ? '#721c24' : '#155724' }}>
          {message.text}
        </div>
      )}

      <form onSubmit={handleUpload}>
        <div style={{ marginBottom: '15px' }}>
          <label style={{ display: 'block', marginBottom: '5px' }}>Archivo (txt, pdf, docx, pptx):</label>
          <input 
            type="file" 
            accept=".txt,.pdf,.docx,.pptx" 
            onChange={handleFileChange} 
            disabled={loading}
            required
          />
        </div>

        <div style={{ marginBottom: '15px' }}>
          <label style={{ display: 'block', marginBottom: '5px' }}>Área / Departamento:</label>
          <select 
            name="department_code" 
            value={metadata.department_code} 
            onChange={handleMetadataChange}
            disabled={loading}
            style={{ width: '100%', padding: '8px' }}
          >
            <option value="SIC-PC">Protección del Consumidor (SIC-PC)</option>
            <option value="SIC-PDP">Datos Personales (SIC-PDP)</option>
            <option value="SIC-COM">Competencia (SIC-COM)</option>
            <option value="SIC-PI">Propiedad Industrial (SIC-PI)</option>
            <option value="SIC-GEN">General / Transversal</option>
          </select>
        </div>

        <div style={{ marginBottom: '15px' }}>
          <label style={{ display: 'block', marginBottom: '5px' }}>Tipo de Solicitud Aplicable:</label>
          <select 
            name="ticket_type" 
            value={metadata.ticket_type} 
            onChange={handleMetadataChange}
            disabled={loading}
            style={{ width: '100%', padding: '8px' }}
          >
            <option value="peticion">Petición</option>
            <option value="queja">Queja</option>
            <option value="reclamo">Reclamo</option>
            <option value="denuncia">Denuncia</option>
            <option value="sugerencia">Sugerencia</option>
          </select>
        </div>

        <div style={{ marginBottom: '20px' }}>
          <label style={{ display: 'block', marginBottom: '5px' }}>Descripción (opcional):</label>
          <textarea 
            name="descripcion" 
            value={metadata.descripcion} 
            onChange={handleMetadataChange}
            disabled={loading}
            rows="3"
            style={{ width: '100%', padding: '8px' }}
            placeholder="Ej: Manual de políticas de devoluciones versión 2026..."
          />
        </div>

        {/* Using a generic button or native if Button isn't imported successfully */}
        <button 
          type="submit" 
          disabled={loading || !file}
          style={{ padding: '10px 20px', cursor: (loading || !file) ? 'not-allowed' : 'pointer', backgroundColor: '#0056b3', color: 'white', border: 'none', borderRadius: '4px' }}
        >
          {loading ? 'Procesando e indexando...' : 'Cargar Documento a la Base Vectorial'}
        </button>
      </form>
    </div>
  );
};

export default CargaDocumentos;

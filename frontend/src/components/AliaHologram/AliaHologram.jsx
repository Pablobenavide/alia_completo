import { useRef } from 'react';
import './AliaHologram.css';
import { useAliaHologramCanvas } from './useAliaHologramCanvas';

export default function AliaHologram({
  mockupSrc = '/alia-woman_2.jpg',
  cropRegion,
  className = '',
}) {
  const containerRef = useRef(null);
  const canvasRef = useRef(null);

  const cropX = cropRegion?.x ?? 0.34;
  const cropY = cropRegion?.y ?? 0.53;
  const cropW = cropRegion?.w ?? 0.155;
  const cropH = cropRegion?.h ?? 0.355;

  useAliaHologramCanvas({
    containerRef,
    canvasRef,
    mockupSrc,
    cropX,
    cropY,
    cropW,
    cropH,
  });

  return (
    <div
      ref={containerRef}
      className={`alia-hologram-container ${className}`}
      aria-hidden="true"
    >
      <div className="alia-hologram-ambient-glow" />
      <canvas ref={canvasRef} className="alia-hologram-canvas" />
      <div className="alia-hologram-vignette" />
    </div>
  );
}

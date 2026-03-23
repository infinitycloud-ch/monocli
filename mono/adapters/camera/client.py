"""
Adaptateur Camera Mock MVP pour MonoCLI
Sprint 7.1 - Camera State Persistence
Développeur : TOURNESOL1 - Équipe TMUX
"""

import os
import time
import logging
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from .state import CameraStateManager


class CameraAdapter:
    """Adaptateur Camera Mock MVP avec état persistant"""

    def __init__(self):
        self.capture_dir = Path.home() / ".mono" / "capture"
        self.capture_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(__name__)

        # Gestionnaire d'état persistant
        self.state_manager = CameraStateManager()

    def capture(self, filename=None):
        """
        Générer une image mock (frame.png) sous ~/.mono/capture/
        Retourne le chemin de l'image générée pour l'agent
        """
        try:
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"frame_{timestamp}.png"

            if not filename.endswith('.png'):
                filename = f"{filename}.png"

            image_path = self.capture_dir / filename

            # Obtenir l'état actuel de la caméra depuis le state manager
            current_state = self.state_manager.read_state()
            pan_angle = current_state.get('pan_angle', 0.0)
            tilt_angle = current_state.get('tilt_angle', 0.0)
            zoom_factor = current_state.get('zoom_factor', 1.0)

            # Créer une image mock de 640x480 pixels
            width, height = 640, 480
            image = Image.new('RGB', (width, height), color='lightblue')
            draw = ImageDraw.Draw(image)

            # Ajouter des éléments visuels pour simuler une vraie capture
            # Horizon
            draw.line([(0, height//2), (width, height//2)], fill='darkblue', width=2)

            # Sol/terrain
            draw.rectangle([(0, height//2), (width, height)], fill='green')

            # Ciel avec nuages
            draw.ellipse([(100, 80), (200, 120)], fill='white')
            draw.ellipse([(300, 60), (400, 100)], fill='white')
            draw.ellipse([(500, 90), (580, 130)], fill='white')

            # Informations de la caméra dans l'image
            timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            camera_info = [
                f"MonoCLI Camera Mock - {timestamp_str}",
                f"Pan: {pan_angle:.1f}° | Tilt: {tilt_angle:.1f}°",
                f"Zoom: {zoom_factor:.1f}x",
                f"Position: ~/.mono/capture/{filename}"
            ]

            # Essayer de charger une police, fallback sur police par défaut
            try:
                font = ImageFont.truetype("Arial.ttf", 12)
            except:
                font = ImageFont.load_default()

            # Dessiner les informations avec fond semi-transparent
            y_offset = 10
            for info in camera_info:
                # Fond semi-transparent
                bbox = draw.textbbox((10, y_offset), info, font=font)
                draw.rectangle(bbox, fill='black')
                # Texte
                draw.text((10, y_offset), info, fill='white', font=font)
                y_offset += 20

            # Réticule au centre
            center_x, center_y = width//2, height//2
            draw.line([(center_x-20, center_y), (center_x+20, center_y)], fill='red', width=2)
            draw.line([(center_x, center_y-20), (center_x, center_y+20)], fill='red', width=2)

            # Sauvegarder l'image
            image.save(image_path, 'PNG')

            # Logger l'action
            self.logger.info(f"Image mock générée: {image_path}")

            return {
                'success': True,
                'image_path': str(image_path),
                'filename': filename,
                'size': image_path.stat().st_size,
                'dimensions': f"{width}x{height}",
                'timestamp': timestamp_str,
                'camera_state': {
                    'pan': pan_angle,
                    'tilt': tilt_angle,
                    'zoom': zoom_factor
                }
            }

        except Exception as e:
            self.logger.error(f"Erreur capture image: {e}")
            current_state = self.state_manager.read_state()
            return {
                'success': False,
                'error': str(e),
                'camera_state': {
                    'pan': current_state.get('pan_angle', 0.0),
                    'tilt': current_state.get('tilt_angle', 0.0),
                    'zoom': current_state.get('zoom_factor', 1.0)
                }
            }

    def pan(self, degrees):
        """
        Ajuster l'angle de panoramique avec état persistant
        """
        try:
            result = self.state_manager.update_pan(degrees)
            if result['success']:
                self.logger.info(f"Camera pan: {result['old_angle']:.1f}° → {result['new_angle']:.1f}°")
            return result
        except Exception as e:
            self.logger.error(f"Erreur pan camera: {e}")
            return {
                'success': False,
                'action': 'pan',
                'error': str(e)
            }

    def tilt(self, degrees):
        """
        Ajuster l'angle d'inclinaison avec état persistant
        """
        try:
            result = self.state_manager.update_tilt(degrees)
            if result['success']:
                self.logger.info(f"Camera tilt: {result['old_angle']:.1f}° → {result['new_angle']:.1f}°")
            return result
        except Exception as e:
            self.logger.error(f"Erreur tilt camera: {e}")
            return {
                'success': False,
                'action': 'tilt',
                'error': str(e)
            }

    def zoom(self, factor):
        """
        Ajuster le facteur de zoom avec état persistant
        """
        try:
            result = self.state_manager.update_zoom(factor)
            if result['success']:
                self.logger.info(f"Camera zoom: {result['old_factor']:.1f}x → {result['new_factor']:.1f}x")
            return result
        except Exception as e:
            self.logger.error(f"Erreur zoom camera: {e}")
            return {
                'success': False,
                'action': 'zoom',
                'error': str(e)
            }

    def record(self, mode):
        """
        Contrôler l'enregistrement avec état persistant
        Modes supportés: 'start', 'stop', 'pause', 'resume'
        """
        try:
            result = self.state_manager.update_recording(mode)
            if result['success']:
                self.logger.info(f"Camera record: mode {mode} - {result['message']}")
            return result
        except Exception as e:
            self.logger.error(f"Erreur record camera: {e}")
            return {
                'success': False,
                'action': 'record',
                'mode': mode,
                'error': str(e)
            }

    def status(self):
        """
        Obtenir l'état actuel de la caméra depuis le state manager
        """
        try:
            current_state = self.state_manager.read_state()
            return {
                'pan_angle': current_state.get('pan_angle', 0.0),
                'tilt_angle': current_state.get('tilt_angle', 0.0),
                'zoom_factor': current_state.get('zoom_factor', 1.0),
                'recording': current_state.get('recording', False),
                'recording_mode': current_state.get('recording_mode', None),
                'capture_dir': str(self.capture_dir),
                'last_capture': self._get_last_capture(),
                'state_file_info': {
                    'last_updated': current_state.get('last_updated', None),
                    'created_at': current_state.get('created_at', None),
                    'version': current_state.get('version', '1.0.0')
                }
            }
        except Exception as e:
            self.logger.error(f"Erreur status camera: {e}")
            return {
                'error': str(e),
                'pan_angle': 0.0,
                'tilt_angle': 0.0,
                'zoom_factor': 1.0,
                'recording': False,
                'recording_mode': None,
                'capture_dir': str(self.capture_dir)
            }

    def reset(self):
        """
        Remettre l'état caméra à zéro via le state manager
        """
        try:
            result = self.state_manager.reset_state()
            if result['success']:
                self.logger.info("État caméra remis à zéro")
            return result
        except Exception as e:
            self.logger.error(f"Erreur reset camera: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': "Erreur lors de la remise à zéro"
            }

    def get_full_status(self):
        """
        Obtenir le statut complet avec informations sur le fichier d'état
        """
        return self.state_manager.get_status()

    def _get_last_capture(self):
        """
        Obtenir des informations sur la dernière capture
        """
        try:
            png_files = list(self.capture_dir.glob("*.png"))
            if png_files:
                latest_file = max(png_files, key=lambda p: p.stat().st_mtime)
                return {
                    'filename': latest_file.name,
                    'path': str(latest_file),
                    'size': latest_file.stat().st_size,
                    'modified': datetime.fromtimestamp(latest_file.stat().st_mtime).isoformat()
                }
            return None
        except Exception:
            return None
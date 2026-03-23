"""
Gestion d'état persistant pour Camera Mock MVP
Sprint 7.1 - Camera State Persistence
Développeur : TOURNESOL1 - Équipe TMUX
"""

import json
import threading
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional


class CameraStateManager:
    """Gestionnaire d'état persistant pour la caméra avec verrouillage"""

    def __init__(self):
        self.state_dir = Path.home() / ".mono"
        self.state_file = self.state_dir / "camera_state.json"
        self.lock = threading.Lock()
        self.logger = logging.getLogger(__name__)

        # Créer le répertoire s'il n'existe pas
        self.state_dir.mkdir(exist_ok=True)

        # Schéma par défaut
        self.default_state = {
            "pan_angle": 0.0,
            "tilt_angle": 0.0,
            "zoom_factor": 1.0,
            "recording": False,
            "recording_mode": None,
            "last_updated": None,
            "created_at": None,
            "version": "1.0.0"
        }

        # Créer le fichier d'état s'il n'existe pas
        self._ensure_state_file_exists()

    def _ensure_state_file_exists(self):
        """S'assurer que le fichier d'état existe avec le schéma par défaut"""
        if not self.state_file.exists():
            initial_state = self.default_state.copy()
            initial_state["created_at"] = datetime.now().isoformat()
            initial_state["last_updated"] = datetime.now().isoformat()

            try:
                with open(self.state_file, 'w', encoding='utf-8') as f:
                    json.dump(initial_state, f, indent=2, ensure_ascii=False)
                self.logger.info(f"Fichier d'état caméra créé: {self.state_file}")
            except Exception as e:
                self.logger.error(f"Erreur création fichier d'état: {e}")

    def _clamp_values(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Appliquer les contraintes/clamps aux valeurs"""
        clamped_state = state.copy()

        # Clamp pan_angle entre -180 et 180 degrés
        if 'pan_angle' in clamped_state:
            clamped_state['pan_angle'] = max(-180.0, min(180.0, float(clamped_state['pan_angle'])))

        # Clamp tilt_angle entre -90 et 90 degrés
        if 'tilt_angle' in clamped_state:
            clamped_state['tilt_angle'] = max(-90.0, min(90.0, float(clamped_state['tilt_angle'])))

        # Clamp zoom_factor entre 1.0 et 10.0x
        if 'zoom_factor' in clamped_state:
            clamped_state['zoom_factor'] = max(1.0, min(10.0, float(clamped_state['zoom_factor'])))

        # Valider recording comme boolean
        if 'recording' in clamped_state:
            clamped_state['recording'] = bool(clamped_state['recording'])

        # Valider recording_mode
        if 'recording_mode' in clamped_state:
            valid_modes = [None, 'recording', 'paused']
            if clamped_state['recording_mode'] not in valid_modes:
                clamped_state['recording_mode'] = None

        return clamped_state

    def read_state(self) -> Dict[str, Any]:
        """Lire l'état actuel avec verrouillage"""
        try:
            with self.lock:
                if not self.state_file.exists():
                    # Ne pas appeler _ensure_state_file_exists() ici pour éviter la récursion
                    default_state = self.default_state.copy()
                    default_state["created_at"] = datetime.now().isoformat()
                    default_state["last_updated"] = datetime.now().isoformat()

                    with open(self.state_file, 'w', encoding='utf-8') as f:
                        json.dump(default_state, f, indent=2, ensure_ascii=False)

                    return default_state

                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)

                # Fusionner avec les valeurs par défaut pour gérer les mises à jour de schéma
                merged_state = self.default_state.copy()
                merged_state.update(state)

                return self._clamp_values(merged_state)

        except (json.JSONDecodeError, FileNotFoundError) as e:
            self.logger.error(f"Erreur lecture état caméra: {e}")
            # Retourner état par défaut en cas d'erreur
            default_state = self.default_state.copy()
            default_state["created_at"] = datetime.now().isoformat()
            default_state["last_updated"] = datetime.now().isoformat()
            return default_state
        except Exception as e:
            self.logger.error(f"Erreur inattendue lecture état: {e}")
            return self.default_state.copy()

    def write_state(self, updates: Dict[str, Any]) -> bool:
        """Écrire les mises à jour d'état avec verrouillage"""
        try:
            with self.lock:
                # Lire l'état actuel directement (sans appeler read_state qui va re-prendre le lock)
                if self.state_file.exists():
                    with open(self.state_file, 'r', encoding='utf-8') as f:
                        current_state = json.load(f)
                else:
                    current_state = self.default_state.copy()
                    current_state["created_at"] = datetime.now().isoformat()

                # Appliquer les mises à jour
                current_state.update(updates)
                current_state["last_updated"] = datetime.now().isoformat()

                # Appliquer les contraintes
                clamped_state = self._clamp_values(current_state)

                # Écrire le fichier
                with open(self.state_file, 'w', encoding='utf-8') as f:
                    json.dump(clamped_state, f, indent=2, ensure_ascii=False)

                self.logger.info(f"État caméra mis à jour: {list(updates.keys())}")
                return True

        except Exception as e:
            self.logger.error(f"Erreur écriture état caméra: {e}")
            return False

    def update_pan(self, degrees: float) -> Dict[str, Any]:
        """Mettre à jour l'angle de panoramique"""
        old_state = self.read_state()
        old_angle = old_state.get('pan_angle', 0.0)

        success = self.write_state({'pan_angle': degrees})

        new_state = self.read_state()
        new_angle = new_state.get('pan_angle', 0.0)

        return {
            'success': success,
            'action': 'pan',
            'old_angle': old_angle,
            'new_angle': new_angle,
            'clamped': new_angle != degrees,
            'message': f"Panoramique ajusté à {new_angle:.1f}°"
        }

    def update_tilt(self, degrees: float) -> Dict[str, Any]:
        """Mettre à jour l'angle d'inclinaison"""
        old_state = self.read_state()
        old_angle = old_state.get('tilt_angle', 0.0)

        success = self.write_state({'tilt_angle': degrees})

        new_state = self.read_state()
        new_angle = new_state.get('tilt_angle', 0.0)

        return {
            'success': success,
            'action': 'tilt',
            'old_angle': old_angle,
            'new_angle': new_angle,
            'clamped': new_angle != degrees,
            'message': f"Inclinaison ajustée à {new_angle:.1f}°"
        }

    def update_zoom(self, factor: float) -> Dict[str, Any]:
        """Mettre à jour le facteur de zoom"""
        old_state = self.read_state()
        old_factor = old_state.get('zoom_factor', 1.0)

        success = self.write_state({'zoom_factor': factor})

        new_state = self.read_state()
        new_factor = new_state.get('zoom_factor', 1.0)

        return {
            'success': success,
            'action': 'zoom',
            'old_factor': old_factor,
            'new_factor': new_factor,
            'clamped': new_factor != factor,
            'message': f"Zoom ajusté à {new_factor:.1f}x"
        }

    def update_recording(self, mode: str) -> Dict[str, Any]:
        """Mettre à jour l'état d'enregistrement"""
        old_state = self.read_state()
        old_recording = old_state.get('recording', False)
        old_mode = old_state.get('recording_mode', None)

        success = False
        message = ""

        if mode.lower() == 'start':
            success = self.write_state({'recording': True, 'recording_mode': 'recording'})
            message = "Enregistrement démarré"
        elif mode.lower() == 'stop':
            success = self.write_state({'recording': False, 'recording_mode': None})
            message = "Enregistrement arrêté"
        elif mode.lower() == 'pause':
            if old_recording:
                success = self.write_state({'recording_mode': 'paused'})
                message = "Enregistrement mis en pause"
            else:
                success = True
                message = "Aucun enregistrement en cours"
        elif mode.lower() == 'resume':
            if old_recording:
                success = self.write_state({'recording_mode': 'recording'})
                message = "Enregistrement repris"
            else:
                success = True
                message = "Aucun enregistrement en cours"
        else:
            return {
                'success': False,
                'action': 'record',
                'mode': mode,
                'error': f"Mode d'enregistrement non supporté: {mode}"
            }

        new_state = self.read_state()

        return {
            'success': success,
            'action': 'record',
            'mode': mode,
            'recording': new_state.get('recording', False),
            'recording_mode': new_state.get('recording_mode', None),
            'message': message
        }

    def reset_state(self) -> Dict[str, Any]:
        """Remettre l'état caméra à l'état neutre par défaut"""
        try:
            reset_state = self.default_state.copy()
            reset_state["last_updated"] = datetime.now().isoformat()
            reset_state["created_at"] = self.read_state().get('created_at', datetime.now().isoformat())

            success = self.write_state(reset_state)

            return {
                'success': success,
                'message': "État caméra remis à zéro" if success else "Erreur lors de la remise à zéro",
                'state': self.read_state() if success else None
            }
        except Exception as e:
            self.logger.error(f"Erreur reset état caméra: {e}")
            return {
                'success': False,
                'error': str(e),
                'message': "Erreur lors de la remise à zéro"
            }

    def get_status(self) -> Dict[str, Any]:
        """Obtenir le statut complet de la caméra"""
        try:
            state = self.read_state()

            # Ajouter des informations supplémentaires sur le fichier
            file_info = {}
            if self.state_file.exists():
                stat = self.state_file.stat()
                file_info = {
                    'file_size': stat.st_size,
                    'file_modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                    'file_path': str(self.state_file)
                }

            return {
                'camera_state': state,
                'file_info': file_info,
                'schema_version': state.get('version', '1.0.0'),
                'state_file_exists': self.state_file.exists()
            }
        except Exception as e:
            self.logger.error(f"Erreur get_status: {e}")
            return {
                'error': str(e),
                'camera_state': self.default_state.copy(),
                'file_info': {},
                'state_file_exists': False
            }
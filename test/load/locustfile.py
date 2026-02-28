"""
Locust Load Testing - EcoTrack Platform
========================================

Module de tests de charge complet pour la plateforme EcoTrack.
Inclut: authentification, navigation, API, formulaires, analyse de performance.

Usage:
    - UI Mode: locust -f locustfile.py
    - Headless: locust -f locustfile.py --headless -u 100 -r 10 -t 5m
"""

from __future__ import annotations

import json
import logging
import os
import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar, Optional

from dotenv import load_dotenv
from locust import HttpUser, TaskSet, between, events, task
from locust.env import Environment
from locust.runners import Runner

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("EcoTrackLoadTest")

# Chargement des variables d'environnement
load_dotenv()


@dataclass
class PerformanceMetrics:
    """Classe pour collecter et analyser les métriques de performance."""
    
    endpoint_times: dict[str, list[float]] = field(default_factory=dict)
    endpoint_errors: dict[str, int] = field(default_factory=dict)
    start_time: float = field(default_factory=time.time)
    
    def record_response(self, endpoint: str, response_time: float, success: bool) -> None:
        """Enregistre le temps de réponse d'un endpoint."""
        if endpoint not in self.endpoint_times:
            self.endpoint_times[endpoint] = []
            self.endpoint_errors[endpoint] = 0
        
        self.endpoint_times[endpoint].append(response_time)
        if not success:
            self.endpoint_errors[endpoint] += 1
    
    def get_slowest_endpoints(self, top_n: int = 10) -> list[tuple[str, float]]:
        """Retourne les N endpoints les plus lents."""
        averages = {
            endpoint: sum(times) / len(times)
            for endpoint, times in self.endpoint_times.items()
            if times
        }
        return sorted(averages.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    def get_error_rates(self) -> dict[str, float]:
        """Calcule le taux d'erreur par endpoint."""
        rates: dict[str, float] = {}
        for endpoint, errors in self.endpoint_errors.items():
            total = len(self.endpoint_times.get(endpoint, []))
            if total > 0:
                rates[endpoint] = (errors / total) * 100
        return rates
    
    def get_average_times(self) -> dict[str, float]:
        """Retourne le temps moyen par endpoint."""
        return {
            endpoint: sum(times) / len(times)
            for endpoint, times in self.endpoint_times.items()
            if times
        }
    
    def print_analysis(self) -> None:
        """Affiche l'analyse complète des performances."""
        print("\n" + "=" * 80)
        print(" ANALYSE DES PERFORMANCES ECOTRACK ")
        print("=" * 80)
        
        # Endpoints les plus lents
        print("\n📊 TOP 10 ENDPOINTS LES PLUS LENTS:")
        print("-" * 60)
        slowest = self.get_slowest_endpoints(10)
        for i, (endpoint, avg_time) in enumerate(slowest, 1):
            print(f"  {i:2}. {endpoint:<40} {avg_time:>8.2f} ms")
        
        # Taux d'erreur
        print("\n⚠️  TAUX D'ERREUR PAR ENDPOINT:")
        print("-" * 60)
        error_rates = self.get_error_rates()
        for endpoint, rate in sorted(error_rates.items(), key=lambda x: x[1], reverse=True):
            status = "🔴" if rate > 5 else "🟡" if rate > 1 else "🟢"
            print(f"  {status} {endpoint:<40} {rate:>6.2f}%")
        
        # Temps moyens
        print("\n⏱️  TEMPS MOYEN PAR ENDPOINT:")
        print("-" * 60)
        avg_times = self.get_average_times()
        for endpoint, avg_time in sorted(avg_times.items(), key=lambda x: x[1]):
            status = "🔴" if avg_time > 1000 else "🟡" if avg_time > 500 else "🟢"
            print(f"  {status} {endpoint:<40} {avg_time:>8.2f} ms")
        
        print("\n" + "=" * 80)


# Instance globale des métriques
performance_metrics = PerformanceMetrics()


@dataclass
class TestConfig:
    """Configuration des tests de charge."""
    
    HOST: str = os.getenv("LOCUST_HOST", "http://localhost:8000")
    TEST_EMAIL: str = os.getenv("TEST_USER_EMAIL", "test@entreprise.com")
    TEST_PASSWORD: str = os.getenv("TEST_USER_PASSWORD", "TestPassword123!")
    MIN_WAIT: float = float(os.getenv("LOCUST_MIN_WAIT", "1"))
    MAX_WAIT: float = float(os.getenv("LOCUST_MAX_WAIT", "3"))


config = TestConfig()


class EcoTrackTaskSet(TaskSet):
    """Ensemble de tâches pour simuler le comportement utilisateur."""
    
    session_cookie: Optional[str] = None
    is_authenticated: bool = False
    
    def on_start(self) -> None:
        """Actions à effectuer au démarrage de l'utilisateur."""
        logger.info(f"Démarrage utilisateur virtuel: {self.user}")
        self._login()
    
    def on_stop(self) -> None:
        """Actions à effectuer à l'arrêt de l'utilisateur."""
        logger.info(f"Arrêt utilisateur virtuel: {self.user}")
        self._logout()
    
    def _login(self) -> bool:
        """
        Effectue l'authentification de l'utilisateur.
        
        Returns:
            bool: True si l'authentification a réussi, False sinon.
        """
        try:
            response = self.client.post(
                "/APP/Serveur/login.php",
                data={
                    "email": config.TEST_EMAIL,
                    "password": config.TEST_PASSWORD
                },
                name="[AUTH] Login",
                allow_redirects=True,
                catch_response=True
            )
            
            with response as r:
                if r.status_code in (200, 302):
                    self.is_authenticated = True
                    logger.info(f"Authentification réussie pour {config.TEST_EMAIL}")
                    r.success()
                    performance_metrics.record_response(
                        "[AUTH] Login",
                        r.elapsed.total_seconds() * 1000,
                        True
                    )
                    return True
                else:
                    logger.warning(f"Échec authentification: HTTP {r.status_code}")
                    r.failure(f"Login failed: HTTP {r.status_code}")
                    performance_metrics.record_response(
                        "[AUTH] Login",
                        r.elapsed.total_seconds() * 1000,
                        False
                    )
                    return False
                    
        except Exception as e:
            logger.error(f"Erreur lors de l'authentification: {e}")
            return False
    
    def _logout(self) -> None:
        """Effectue la déconnexion de l'utilisateur."""
        try:
            self.client.get(
                "/APP/Serveur/logout.php",
                name="[AUTH] Logout"
            )
            self.is_authenticated = False
            logger.info("Déconnexion effectuée")
        except Exception as e:
            logger.error(f"Erreur lors de la déconnexion: {e}")
    
    def _make_request(
        self,
        method: str,
        url: str,
        name: str,
        **kwargs: Any
    ) -> Optional[Any]:
        """
        Effectue une requête HTTP avec gestion des erreurs et métriques.
        
        Args:
            method: Méthode HTTP (GET, POST, etc.)
            url: URL de la requête
            name: Nom pour les rapports Locust
            **kwargs: Arguments supplémentaires pour la requête
            
        Returns:
            Response object ou None en cas d'erreur
        """
        try:
            request_func = getattr(self.client, method.lower())
            kwargs.setdefault("catch_response", True)
            
            response = request_func(url, name=name, **kwargs)
            
            with response as r:
                response_time = r.elapsed.total_seconds() * 1000
                
                if r.status_code >= 400:
                    logger.warning(f"{name} - HTTP {r.status_code}")
                    r.failure(f"HTTP {r.status_code}")
                    performance_metrics.record_response(name, response_time, False)
                else:
                    r.success()
                    performance_metrics.record_response(name, response_time, True)
                    
                return r
                
        except Exception as e:
            logger.error(f"Erreur requête {name}: {e}")
            return None
    
    # ==========================================================================
    # TÂCHES - PAGES PUBLIQUES
    # ==========================================================================
    
    @task(10)
    def get_homepage(self) -> None:
        """Accède à la page d'accueil principale."""
        self._make_request("GET", "/index.html", "[PAGE] Homepage Root")
    
    @task(8)
    def get_app_homepage(self) -> None:
        """Accède à la page d'accueil de l'application."""
        self._make_request("GET", "/APP/index.html", "[PAGE] App Homepage")
    
    @task(5)
    def get_client_homepage(self) -> None:
        """Accède à la page d'accueil client."""
        self._make_request("GET", "/APP/Client/index.html", "[PAGE] Client Homepage")
    
    @task(6)
    def get_connexion_page(self) -> None:
        """Accède à la page de connexion."""
        self._make_request("GET", "/APP/Client/views/connexion.php", "[PAGE] Connexion")
    
    @task(4)
    def get_contact_page(self) -> None:
        """Accède à la page de contact."""
        self._make_request("GET", "/APP/Client/views/contact.php", "[PAGE] Contact")
    
    # ==========================================================================
    # TÂCHES - PAGES AUTHENTIFIÉES
    # ==========================================================================
    
    @task(7)
    def get_user_dashboard(self) -> None:
        """Accède au tableau de bord utilisateur (nécessite auth)."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/index.php", "[AUTH PAGE] Dashboard")
    
    @task(6)
    def get_formulaire_page(self) -> None:
        """Accède à la page du formulaire carbone."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/formulaire.php", "[AUTH PAGE] Formulaire")
    
    @task(5)
    def get_stats_perso(self) -> None:
        """Accède aux statistiques personnelles."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/stat_perso.php", "[AUTH PAGE] Stats Perso")
    
    @task(5)
    def get_stats_entreprise(self) -> None:
        """Accède aux statistiques d'entreprise."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/stat_entreprise.php", "[AUTH PAGE] Stats Entreprise")
    
    @task(6)
    def get_classement(self) -> None:
        """Accède à la page de classement."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/classement.php", "[AUTH PAGE] Classement")
    
    @task(4)
    def get_recompenses(self) -> None:
        """Accède à la page des récompenses."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/recompenses.php", "[AUTH PAGE] Recompenses")
    
    @task(3)
    def get_actualites(self) -> None:
        """Accède à la page des actualités."""
        if not self.is_authenticated:
            self._login()
        self._make_request("GET", "/APP/Client/views/actualites.php", "[AUTH PAGE] Actualites")
    
    # ==========================================================================
    # TÂCHES - API ENDPOINTS
    # ==========================================================================
    
    @task(8)
    def api_get_classement(self) -> None:
        """Récupère les données de classement via l'API."""
        if not self.is_authenticated:
            self._login()
        self._make_request(
            "GET",
            "/APP/Serveur/reqBdd/getclassement.php",
            "[API] Get Classement"
        )
    
    @task(5)
    def api_get_classement_entreprises(self) -> None:
        """Récupère le classement des entreprises via l'API."""
        if not self.is_authenticated:
            self._login()
        self._make_request(
            "GET",
            "/APP/Serveur/reqBdd/getclassemententreprises.php",
            "[API] Get Classement Entreprises"
        )
    
    @task(4)
    def api_get_last_score(self) -> None:
        """Récupère le dernier score de l'utilisateur."""
        if not self.is_authenticated:
            self._login()
        self._make_request(
            "GET",
            "/APP/Serveur/reqBdd/getlastscore.php",
            "[API] Get Last Score"
        )
    
    @task(4)
    def api_get_stat_entreprise(self) -> None:
        """Récupère les statistiques d'entreprise."""
        if not self.is_authenticated:
            self._login()
        self._make_request(
            "GET",
            "/APP/Serveur/reqBdd/getstatentreprise.php",
            "[API] Get Stat Entreprise"
        )
    
    @task(3)
    def api_get_form_data(self) -> None:
        """Récupère les données du formulaire."""
        if not self.is_authenticated:
            self._login()
        self._make_request(
            "GET",
            "/APP/Serveur/reqBdd/getformdata.php",
            "[API] Get Form Data"
        )
    
    # ==========================================================================
    # TÂCHES - SOUMISSION FORMULAIRES
    # ==========================================================================
    
    @task(3)
    def submit_carbon_form(self) -> None:
        """Soumet un formulaire d'évaluation carbone."""
        if not self.is_authenticated:
            self._login()
        
        # Données de formulaire simulées basées sur questions.json
        form_data = self._generate_form_responses()
        
        self._make_request(
            "POST",
            "/APP/Serveur/formulaire.php",
            "[FORM] Submit Carbon Assessment",
            json=form_data,
            headers={"Content-Type": "application/json"}
        )
    
    def _generate_form_responses(self) -> list[dict[str, Any]]:
        """
        Génère des réponses de formulaire aléatoires pour les tests.
        
        Returns:
            Liste de réponses au format attendu par l'API.
        """
        # Simulation de réponses pour les questions du formulaire carbone
        question_ids = [
            "transport_quotidien",
            "alimentation",
            "energie_domicile",
            "consommation",
            "dechets"
        ]
        
        responses = []
        for i, q_id in enumerate(question_ids, 1):
            responses.append({
                "id": i,
                "reponse": random.choice(["A", "B", "C", "D"])
            })
        
        return responses
    
    # ==========================================================================
    # TÂCHES - RESSOURCES STATIQUES
    # ==========================================================================
    
    @task(2)
    def get_css_resources(self) -> None:
        """Charge les fichiers CSS."""
        css_files = [
            "/APP/Client/res/css/global.css",
            "/APP/Client/res/css/connexion.css",
            "/APP/Client/res/css/formulaire.css",
            "/APP/Client/res/css/classement.css"
        ]
        css_file = random.choice(css_files)
        self._make_request("GET", css_file, "[STATIC] CSS")
    
    @task(2)
    def get_js_resources(self) -> None:
        """Charge les fichiers JavaScript."""
        js_files = [
            "/APP/Client/res/js/connexion.js",
            "/APP/Client/res/js/formulaire.js",
            "/APP/Client/res/js/classement.js",
            "/APP/Client/res/js/statperso.js"
        ]
        js_file = random.choice(js_files)
        self._make_request("GET", js_file, "[STATIC] JS")
    
    @task(2)
    def get_questions_json(self) -> None:
        """Charge le fichier de questions JSON."""
        self._make_request(
            "GET",
            "/APP/Client/res/data/questions.json",
            "[STATIC] Questions JSON"
        )
    
    # ==========================================================================
    # TÂCHES - ADMINISTRATION
    # ==========================================================================
    
    @task(1)
    def admin_homepage(self) -> None:
        """Accède à la page d'administration."""
        self._make_request("GET", "/ADMIN/index.php", "[ADMIN] Homepage")
    
    @task(1)
    def admin_inscription(self) -> None:
        """Accède au formulaire d'inscription admin."""
        self._make_request("GET", "/ADMIN/inscription.html", "[ADMIN] Inscription")


class EcoTrackUser(HttpUser):
    """
    Utilisateur virtuel simulant un visiteur de la plateforme EcoTrack.
    
    Attributes:
        host: URL de base du serveur cible
        wait_time: Temps d'attente entre les tâches
        tasks: Ensemble de tâches à exécuter
    """
    
    host: str = config.HOST
    wait_time = between(config.MIN_WAIT, config.MAX_WAIT)
    tasks = [EcoTrackTaskSet]


class UnauthenticatedUser(HttpUser):
    """Utilisateur non authentifié pour tester les pages publiques."""
    
    host: str = config.HOST
    wait_time = between(1, 2)
    weight: int = 3  # Moins fréquent que les utilisateurs authentifiés
    
    @task(10)
    def browse_homepage(self) -> None:
        """Navigation sur la page d'accueil."""
        with self.client.get(
            "/index.html",
            name="[PUBLIC] Homepage",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    @task(5)
    def browse_connexion(self) -> None:
        """Navigation vers la page de connexion."""
        with self.client.get(
            "/APP/Client/views/connexion.php",
            name="[PUBLIC] Connexion",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
    
    @task(3)
    def browse_contact(self) -> None:
        """Navigation vers la page de contact."""
        with self.client.get(
            "/APP/Client/views/contact.php",
            name="[PUBLIC] Contact",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")


# ==============================================================================
# EVENT HANDLERS
# ==============================================================================

@events.test_start.add_listener
def on_test_start(environment: Environment, **kwargs: Any) -> None:
    """Handler appelé au démarrage des tests."""
    logger.info("=" * 60)
    logger.info(" DÉMARRAGE DES TESTS DE CHARGE ECOTRACK")
    logger.info("=" * 60)
    logger.info(f"Host cible: {config.HOST}")
    logger.info(f"Début: {datetime.now().isoformat()}")
    logger.info("=" * 60)


@events.test_stop.add_listener
def on_test_stop(environment: Environment, **kwargs: Any) -> None:
    """Handler appelé à l'arrêt des tests."""
    logger.info("=" * 60)
    logger.info(" FIN DES TESTS DE CHARGE ECOTRACK")
    logger.info("=" * 60)
    logger.info(f"Fin: {datetime.now().isoformat()}")
    
    # Afficher l'analyse des performances
    performance_metrics.print_analysis()


@events.request.add_listener
def on_request(
    request_type: str,
    name: str,
    response_time: float,
    response_length: int,
    response: Any,
    context: Any,
    exception: Optional[Exception],
    **kwargs: Any
) -> None:
    """Handler appelé pour chaque requête."""
    if exception:
        logger.debug(f"❌ {request_type} {name} - Exception: {exception}")
    elif response and response.status_code >= 400:
        logger.debug(f"⚠️  {request_type} {name} - HTTP {response.status_code}")


@events.user_error.add_listener
def on_user_error(
    user_instance: HttpUser,
    exception: Exception,
    tb: Any,
    **kwargs: Any
) -> None:
    """Handler appelé en cas d'erreur utilisateur."""
    logger.error(f"Erreur utilisateur {user_instance}: {exception}")


# ==============================================================================
# HELPER FUNCTIONS
# ==============================================================================

def analyze_performance() -> None:
    """Fonction utilitaire pour analyser les performances collectées."""
    performance_metrics.print_analysis()


def get_slowest_endpoints(top_n: int = 10) -> list[tuple[str, float]]:
    """
    Retourne les N endpoints les plus lents.
    
    Args:
        top_n: Nombre d'endpoints à retourner
        
    Returns:
        Liste de tuples (endpoint, temps_moyen_ms)
    """
    return performance_metrics.get_slowest_endpoints(top_n)


def get_error_rates() -> dict[str, float]:
    """
    Retourne le taux d'erreur par endpoint.
    
    Returns:
        Dictionnaire {endpoint: taux_erreur_pourcentage}
    """
    return performance_metrics.get_error_rates()


if __name__ == "__main__":
    # Point d'entrée pour exécution directe (debug)
    print("EcoTrack Load Testing Module")
    print(f"Host: {config.HOST}")
    print("Utilisez 'locust -f locustfile.py' pour lancer les tests")

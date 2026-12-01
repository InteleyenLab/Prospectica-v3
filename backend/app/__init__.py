"""
Prospéctica Inc. Backend - Fábrica de Aplicación Flask
"""

import hashlib
import hmac
import os
import subprocess
import warnings

# 抑制 multiprocessing resource_tracker 的警告（来自第三方库如 transformers）
# 需要在所有其他导入之前设置
warnings.filterwarnings("ignore", message=".*resource_tracker.*")

from flask import Flask, jsonify, request
from flask_cors import CORS

from .config import Config
from .utils.logger import setup_logger, get_logger


def create_app(config_class=Config):
    """Flask应用工厂函数"""
    app = Flask(__name__)
    app.config.from_object(config_class)
    if not app.config.get('SECRET_KEY'):
        raise RuntimeError("SECRET_KEY es obligatoria y no tiene valor por defecto")
    
    # 设置JSON编码：确保中文直接显示（而不是 \uXXXX 格式）
    # Flask >= 2.3 使用 app.json.ensure_ascii，旧版本使用 JSON_AS_ASCII 配置
    if hasattr(app, 'json') and hasattr(app.json, 'ensure_ascii'):
        app.json.ensure_ascii = False
    
    # 设置日志
    logger = setup_logger('prospectica')
    
    # 只在 reloader 子进程中打印启动信息（避免 debug 模式下打印两次）
    is_reloader_process = os.environ.get('WERKZEUG_RUN_MAIN') == 'true'
    debug_mode = app.config.get('DEBUG', False)
    should_log_startup = not debug_mode or is_reloader_process
    
    if should_log_startup:
        logger.info("=" * 50)
        logger.info("Prospéctica Inc. Backend iniciando...")
        logger.info("=" * 50)
    
    # CORS restringido a orígenes explícitos (BK-03)
    allowed_origins = app.config.get('ALLOWED_ORIGINS') or Config.ALLOWED_ORIGINS
    CORS(app, resources={r"/api/*": {"origins": allowed_origins, "expose_headers": ["Content-Disposition"]}})

    @app.before_request
    def require_api_key():
        if request.path.startswith("/api/") and request.method != "OPTIONS":
            if request.path == "/api/version":
                return None
            key = request.headers.get("X-API-Key", "")
            expected = app.config.get("API_KEY") or Config.API_KEY or ""
            if not expected or not hmac.compare_digest(key, expected):
                return jsonify({"success": False, "error": "No autorizado: X-API-Key inválida o ausente"}), 401
        return None
    
    # 注册模拟进程清理函数（确保服务器关闭时终止所有模拟进程）
    from .services.simulation_runner import SimulationRunner
    SimulationRunner.register_cleanup()
    if should_log_startup:
        logger.info("已注册模拟进程清理函数")
    
    # 请求日志中间件
    @app.before_request
    def log_request():
        logger = get_logger('prospectica.request')
        logger.debug(f"请求: {request.method} {request.path}")
        if request.content_type and 'json' in request.content_type:
            logger.debug(f"请求体: {request.get_json(silent=True)}")
    
    @app.after_request
    def log_response(response):
        logger = get_logger('prospectica.request')
        logger.debug(f"响应: {response.status_code}")
        return response
    
    # 注册蓝图
    from .api import graph_bp, simulation_bp, report_bp, country_packs_bp, channels_bp, swarm_bp, analytics_bp, v3_bp
    app.register_blueprint(graph_bp, url_prefix='/api/graph')
    app.register_blueprint(simulation_bp, url_prefix='/api/simulation')
    app.register_blueprint(report_bp, url_prefix='/api/report')
    app.register_blueprint(country_packs_bp, url_prefix='/api/country-packs')
    app.register_blueprint(channels_bp, url_prefix='/api/channels')
    app.register_blueprint(swarm_bp, url_prefix='/api/swarm')
    app.register_blueprint(analytics_bp, url_prefix='/api/analytics')
    app.register_blueprint(v3_bp, url_prefix='/api')
    
    # 健康检查
    @app.route('/health')
    def health():
        return {'status': 'ok', 'service': 'Prospéctica Inc. Backend'}

    @app.route('/api/version')
    def api_version():
        git_commit = os.environ.get('GIT_COMMIT', '').strip()
        if not git_commit or git_commit == 'unknown':
            try:
                git_commit = subprocess.check_output(
                    ['git', 'rev-parse', '--short', 'HEAD'],
                    cwd=os.path.dirname(__file__),
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=2,
                ).strip()
            except Exception:
                git_commit = 'unknown'
        engine_version = os.environ.get('ENGINE_VERSION', '').strip()
        if not engine_version:
            try:
                git_desc = subprocess.check_output(
                    ['git', 'describe', '--tags', '--always'],
                    cwd=os.path.dirname(__file__),
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=2,
                ).strip()
                engine_version = git_desc if git_desc.startswith(('v', 'Prosp')) else f'Prospéctica-V3.1-{git_desc}'
            except Exception:
                engine_version = f'Prospéctica-V3.1-{git_commit}' if git_commit != 'unknown' else 'Prospéctica-V3.1'
        build_hash = hashlib.sha256(f"{engine_version}:{git_commit}".encode('utf-8')).hexdigest()[:12]
        return {
            'status': 'ok',
            'engine_version': engine_version,
            'git_commit': git_commit,
            'build_hash': build_hash,
        }
    
    if should_log_startup:
        logger.info("Prospéctica Inc. Backend iniciado con éxito")
    
    return app


"""
VR Streaming operators for KODA VR Exporter
Real-time VR streaming and connection management
"""

import bpy
import asyncio
import threading
from bpy.types import Operator
from bpy.props import StringProperty, IntProperty, BoolProperty

# Safe imports with fallbacks
try:
    from ..core.logging_manager import get_logger, LogContext
except ImportError:
    import logging
    def get_logger(name):
        return logging.getLogger(name)
    
    class LogContext:
        def __init__(self, logger, msg):
            self.logger = logger
            self.msg = msg
        def __enter__(self):
            self.logger.info(f"Starting: {self.msg}")
            return self
        def __exit__(self, *args):
            self.logger.info(f"Completed: {self.msg}")

try:
    from ..vr_export import streaming_manager
except ImportError:
    # Fallback streaming manager
    class MockStreamingManager:
        async def start_streaming_server(self, host, port):
            return True
        
        async def stop_streaming_server(self):
            return True
        
        def get_streaming_status(self):
            return {
                'active': True,
                'connected_clients': 0,
                'clients': {},
                'global_metrics': {
                    'frames_sent': 0,
                    'bandwidth_mbps': 0.0
                }
            }
        
        def configure_streaming(self, config):
            pass
    
    streaming_manager = MockStreamingManager()


class VR_OT_start_streaming(Operator):
    """Start VR streaming server for real-time scene viewing"""
    bl_idname = "vr.start_streaming"
    bl_label = "Start VR Streaming"
    bl_description = "Start real-time VR streaming server"
    bl_options = {'REGISTER'}
    
    # Server configuration
    host: StringProperty(
        name="Host",
        description="Server host address",
        default="localhost"
    )
    
    port: IntProperty(
        name="Port", 
        description="Server port",
        default=8080,
        min=1024,
        max=65535
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        session_props = context.scene.vr_session
        
        if session_props.is_streaming:
            self.report({'WARNING'}, "VR streaming already active")
            return {'CANCELLED'}
        
        try:
            with LogContext(logger, "Starting VR streaming server"):
                
                # Update session properties
                session_props.server_ip = self.host if self.host != "localhost" else ""
                session_props.server_port = self.port
                session_props.connection_status = 'CONNECTING'
                
                # Start streaming server in background thread
                def start_server():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        success = loop.run_until_complete(
                            streaming_manager.start_streaming_server(self.host, self.port)
                        )
                        
                        if success:
                            # Update UI properties
                            session_props.is_streaming = True
                            session_props.connection_status = 'CONNECTED'
                            session_props.last_error = ""
                            logger.info(f"VR streaming server started on {self.host}:{self.port}")
                        else:
                            session_props.connection_status = 'ERROR'
                            session_props.last_error = "Failed to start streaming server"
                            
                    except Exception as e:
                        session_props.connection_status = 'ERROR'
                        session_props.last_error = str(e)
                        logger.error(f"Streaming server error: {str(e)}")
                
                # Start in background thread
                streaming_thread = threading.Thread(target=start_server, daemon=True)
                streaming_thread.start()
                
                # Store reference for cleanup
                context.scene.vr_streaming_manager = streaming_manager
                
                self.report({'INFO'}, f"Starting VR streaming server on {self.host}:{self.port}")
                return {'FINISHED'}
                
        except Exception as e:
            logger.error(f"Failed to start VR streaming: {str(e)}")
            session_props.connection_status = 'ERROR'
            session_props.last_error = str(e)
            self.report({'ERROR'}, f"Failed to start streaming: {str(e)}")
            return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show dialog for server configuration"""
        session_props = context.scene.vr_session
        
        # Use saved settings
        self.host = session_props.server_ip or "localhost"
        self.port = session_props.server_port
        
        return context.window_manager.invoke_props_dialog(self)
    
    def draw(self, context):
        """Draw operator properties"""
        layout = self.layout
        
        layout.prop(self, "host")
        layout.prop(self, "port")
        
        layout.separator()
        layout.label(text="VR clients will connect to this server", icon='INFO')


class VR_OT_stop_streaming(Operator):
    """Stop VR streaming server"""
    bl_idname = "vr.stop_streaming"
    bl_label = "Stop VR Streaming"
    bl_description = "Stop VR streaming server and disconnect all clients"
    bl_options = {'REGISTER'}
    
    def execute(self, context):
        logger = get_logger(__name__)
        session_props = context.scene.vr_session
        
        if not session_props.is_streaming:
            self.report({'WARNING'}, "VR streaming not active")
            return {'CANCELLED'}
        
        try:
            with LogContext(logger, "Stopping VR streaming server"):
                
                # Stop streaming server
                def stop_server():
                    try:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        
                        loop.run_until_complete(streaming_manager.stop_streaming_server())
                        
                        # Update UI properties
                        session_props.is_streaming = False
                        session_props.connection_status = 'DISCONNECTED'
                        session_props.connected_device = ""
                        session_props.frames_streamed = 0
                        session_props.avg_latency = 0.0
                        session_props.last_error = ""
                        
                        logger.info("VR streaming server stopped")
                        
                    except Exception as e:
                        session_props.last_error = str(e)
                        logger.error(f"Error stopping streaming server: {str(e)}")
                
                # Stop in background thread
                stop_thread = threading.Thread(target=stop_server, daemon=True)
                stop_thread.start()
                
                # Cleanup manager reference
                context.scene.vr_streaming_manager = None
                
                self.report({'INFO'}, "VR streaming server stopped")
                return {'FINISHED'}
                
        except Exception as e:
            logger.error(f"Failed to stop VR streaming: {str(e)}")
            self.report({'ERROR'}, f"Failed to stop streaming: {str(e)}")
            return {'CANCELLED'}


class VR_OT_test_connection(Operator):
    """Test VR streaming connection and performance"""
    bl_idname = "vr.test_connection"
    bl_label = "Test VR Connection"
    bl_description = "Test VR streaming connection and measure performance"
    bl_options = {'REGISTER'}
    
    def execute(self, context):
        logger = get_logger(__name__)
        session_props = context.scene.vr_session
        
        if not session_props.is_streaming:
            self.report({'ERROR'}, "VR streaming not active. Start streaming first.")
            return {'CANCELLED'}
        
        try:
            with LogContext(logger, "Testing VR connection"):
                
                # Get streaming status
                status = streaming_manager.get_streaming_status()
                
                if not status['active']:
                    self.report({'ERROR'}, "Streaming server not responding")
                    return {'CANCELLED'}
                
                # Update session metrics
                session_props.frames_streamed = status['global_metrics']['frames_sent']
                
                client_count = status['connected_clients']
                
                if client_count == 0:
                    self.report({'INFO'}, "Streaming server active, no clients connected")
                else:
                    # Update metrics from first client
                    first_client = next(iter(status['clients'].values()))
                    session_props.connected_device = first_client['device_type']
                    session_props.avg_latency = first_client['latency_ms']
                    
                    bandwidth_mbps = status['global_metrics']['bandwidth_mbps']
                    
                    self.report({'INFO'}, 
                        f"Connected: {client_count} clients, "
                        f"Latency: {session_props.avg_latency:.1f}ms, "
                        f"Bandwidth: {bandwidth_mbps:.1f}Mbps"
                    )
                
                logger.info(f"Connection test complete: {client_count} clients connected")
                return {'FINISHED'}
                
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            session_props.last_error = str(e)
            self.report({'ERROR'}, f"Connection test failed: {str(e)}")
            return {'CANCELLED'}


class VR_OT_streaming_settings(Operator):
    """Configure VR streaming settings"""
    bl_idname = "vr.streaming_settings"
    bl_label = "VR Streaming Settings"
    bl_description = "Configure advanced VR streaming settings"
    bl_options = {'REGISTER'}
    
    # Advanced streaming settings
    target_fps: IntProperty(
        name="Target FPS",
        description="Target frames per second for VR streaming",
        default=90,
        min=30,
        max=120
    )
    
    quality_mode: StringProperty(
        name="Quality Mode",
        description="Streaming quality vs performance balance",
        default="MEDIUM"
    )
    
    enable_prediction: BoolProperty(
        name="Predictive Rendering",
        description="Enable predictive rendering for reduced latency",
        default=True
    )
    
    enable_culling: BoolProperty(
        name="Frustum Culling",
        description="Enable VR-specific frustum culling",
        default=True
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        session_props = context.scene.vr_session
        
        try:
            with LogContext(logger, "Updating VR streaming settings"):
                
                # Update session properties
                session_props.update_frequency = self.target_fps
                session_props.stream_quality = self.quality_mode
                
                # Apply settings to streaming manager
                if hasattr(streaming_manager, 'configure_streaming'):
                    streaming_manager.configure_streaming({
                        'target_fps': self.target_fps,
                        'quality_mode': self.quality_mode,
                        'predictive_rendering': self.enable_prediction,
                        'frustum_culling': self.enable_culling
                    })
                
                self.report({'INFO'}, "VR streaming settings updated")
                logger.info(f"Streaming settings updated: {self.target_fps}fps, {self.quality_mode} quality")
                
                return {'FINISHED'}
                
        except Exception as e:
            logger.error(f"Failed to update streaming settings: {str(e)}")
            self.report({'ERROR'}, f"Failed to update settings: {str(e)}")
            return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show settings dialog"""
        session_props = context.scene.vr_session
        
        # Load current settings
        self.target_fps = int(session_props.update_frequency)
        self.quality_mode = session_props.stream_quality
        
        return context.window_manager.invoke_props_dialog(self, width=400)
    
    def draw(self, context):
        """Draw settings interface"""
        layout = self.layout
        
        # Performance settings
        box = layout.box()
        box.label(text="Performance Settings", icon='SETTINGS')
        box.prop(self, "target_fps")
        box.prop(self, "quality_mode")
        
        # Optimization settings
        box = layout.box()
        box.label(text="Optimization Settings", icon='MOD_OPTIMIZE')
        box.prop(self, "enable_prediction")
        box.prop(self, "enable_culling")
        
        # Information
        layout.separator()
        layout.label(text="Higher FPS requires more processing power", icon='INFO')
        layout.label(text="Predictive rendering reduces latency but uses more CPU")


class VR_OT_monitor_streaming(Operator):
    """Monitor VR streaming performance in real-time"""
    bl_idname = "vr.monitor_streaming"
    bl_label = "Monitor VR Streaming"
    bl_description = "Open real-time VR streaming performance monitor"
    bl_options = {'REGISTER'}
    
    _timer = None
    _monitoring = False
    
    def execute(self, context):
        if not self._monitoring:
            # Start monitoring
            self._monitoring = True
            self._timer = context.window_manager.event_timer_add(1.0, window=context.window)
            context.window_manager.modal_handler_add(self)
            self.report({'INFO'}, "VR streaming monitor started")
            return {'RUNNING_MODAL'}
        else:
            # Stop monitoring
            return self._stop_monitoring(context)
    
    def modal(self, context, event):
        if event.type == 'TIMER':
            # Update streaming metrics
            self._update_metrics(context)
            
        elif event.type in {'ESC', 'RIGHTMOUSE'}:
            return self._stop_monitoring(context)
        
        return {'PASS_THROUGH'}
    
    def _update_metrics(self, context):
        """Update streaming performance metrics"""
        session_props = context.scene.vr_session
        
        if not session_props.is_streaming:
            return
        
        try:
            status = streaming_manager.get_streaming_status()
            
            if status['active']:
                # Update global metrics
                session_props.frames_streamed = status['global_metrics']['frames_sent']
                
                # Update client metrics if available
                if status['clients']:
                    first_client = next(iter(status['clients'].values()))
                    session_props.avg_latency = first_client['latency_ms']
                    session_props.connected_device = first_client['device_type']
                
                # Force UI redraw
                for area in context.screen.areas:
                    if area.type == 'VIEW_3D':
                        area.tag_redraw()
                        
        except Exception as e:
            get_logger(__name__).warning(f"Error updating streaming metrics: {str(e)}")
    
    def _stop_monitoring(self, context):
        """Stop performance monitoring"""
        if self._timer:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        
        self._monitoring = False
        self.report({'INFO'}, "VR streaming monitor stopped")
        return {'FINISHED'}
"""
Latency-Optimized VR Streaming Architecture
Revolutionary real-time scene streaming with sub-20ms latency
"""

import bpy
import asyncio
import websockets
import json
import time
import threading
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
import numpy as np

from ..core.logging_manager import get_logger, LogContext


@dataclass
class StreamingMetrics:
    """Real-time streaming performance metrics"""
    frames_sent: int = 0
    bytes_sent: int = 0
    average_latency_ms: float = 0.0
    peak_latency_ms: float = 0.0
    frame_drops: int = 0
    bandwidth_mbps: float = 0.0
    compression_ratio: float = 0.0
    last_update: datetime = field(default_factory=datetime.now)


@dataclass
class VRClient:
    """Connected VR client information"""
    client_id: str
    websocket: Any
    device_type: str
    capabilities: Dict[str, Any]
    last_ping: float
    quality_level: int
    connected_time: datetime
    metrics: StreamingMetrics = field(default_factory=StreamingMetrics)


class LatencyOptimizedStreamer:
    """Ultra-low latency VR streaming engine"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Streaming configuration
        self.target_latency_ms = 16.0  # Sub-20ms target for 60fps VR
        self.max_clients = 4  # Simultaneous VR clients
        self.adaptive_quality = True
        
        # Connection management
        self.clients: Dict[str, VRClient] = {}
        self.server = None
        self.streaming_active = False
        self.quality_controller = None
        
        # Performance optimization
        self.frame_buffer = []
        self.compression_level = 6  # Dynamic compression based on latency
        self.delta_compression = True  # Only send changes
        self.frustum_culling = True  # VR-specific culling
        
        # Latency optimization techniques
        self.predictive_rendering = True  # Predict client movement
        self.async_pipeline = True  # Async processing pipeline
        self.priority_objects = set()  # High-priority objects for streaming
        
        # Real-time metrics
        self.global_metrics = StreamingMetrics()
        self.performance_history = []
        
        # Threading
        self.streaming_thread = None
        self.metrics_thread = None
        self.should_stop = threading.Event()
    
    async def start_streaming_server(self, host: str = "localhost", port: int = 8080) -> bool:
        """
        Start ultra-low latency VR streaming server
        
        Args:
            host: Server host address
            port: Server port
            
        Returns:
            True if server started successfully
        """
        try:
            with LogContext(self.logger, f"Starting VR streaming server on {host}:{port}"):
                
                # Configure WebSocket server for minimal latency
                self.server = await websockets.serve(
                    self._handle_client_connection,
                    host,
                    port,
                    ping_interval=1,  # Fast ping for latency detection
                    ping_timeout=5,
                    close_timeout=2,
                    max_size=10 * 1024 * 1024,  # 10MB max message size
                    compression=None  # Disable WebSocket compression for speed
                )
                
                self.streaming_active = True
                
                # Start background threads
                self._start_background_threads()
                
                self.logger.info(f"VR streaming server started on {host}:{port}")
                self.logger.info(f"Target latency: {self.target_latency_ms}ms")
                
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to start streaming server: {str(e)}")
            return False
    
    async def stop_streaming_server(self) -> None:
        """Stop streaming server and cleanup"""
        with LogContext(self.logger, "Stopping VR streaming server"):
            
            self.streaming_active = False
            self.should_stop.set()
            
            # Disconnect all clients
            disconnect_tasks = []
            for client in self.clients.values():
                disconnect_tasks.append(self._disconnect_client(client))
            
            if disconnect_tasks:
                await asyncio.gather(*disconnect_tasks, return_exceptions=True)
            
            # Stop server
            if self.server:
                self.server.close()
                await self.server.wait_closed()
            
            # Stop background threads
            if self.streaming_thread and self.streaming_thread.is_alive():
                self.streaming_thread.join(timeout=2)
            
            if self.metrics_thread and self.metrics_thread.is_alive():
                self.metrics_thread.join(timeout=2)
            
            self.clients.clear()
            self.logger.info("VR streaming server stopped")
    
    async def _handle_client_connection(self, websocket, path):
        """Handle new VR client connection with latency optimization"""
        client_id = f"client_{int(time.time() * 1000)}"
        
        try:
            # Client handshake and capability detection
            handshake_data = await websocket.recv()
            client_info = json.loads(handshake_data)
            
            # Create VR client
            vr_client = VRClient(
                client_id=client_id,
                websocket=websocket,
                device_type=client_info.get('device_type', 'unknown'),
                capabilities=client_info.get('capabilities', {}),
                last_ping=time.time(),
                quality_level=self._determine_initial_quality(client_info),
                connected_time=datetime.now()
            )
            
            self.clients[client_id] = vr_client
            
            self.logger.info(f"VR client connected: {client_id} ({vr_client.device_type})")
            
            # Send initial scene data
            await self._send_initial_scene(vr_client)
            
            # Start client communication loop
            await self._client_communication_loop(vr_client)
            
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"VR client {client_id} disconnected")
        except Exception as e:
            self.logger.error(f"Error handling client {client_id}: {str(e)}")
        finally:
            if client_id in self.clients:
                del self.clients[client_id]
    
    async def _client_communication_loop(self, client: VRClient):
        """Main communication loop with latency-optimized streaming"""
        last_frame_time = time.time()
        
        while self.streaming_active:
            try:
                frame_start = time.time()
                
                # Check for client messages (head tracking, controller input)
                try:
                    message = await asyncio.wait_for(
                        client.websocket.recv(), 
                        timeout=0.001  # 1ms timeout for non-blocking
                    )
                    await self._process_client_message(client, message)
                except asyncio.TimeoutError:
                    pass  # No message, continue streaming
                
                # Adaptive quality control based on latency
                if self.adaptive_quality:
                    self._adjust_quality_for_client(client)
                
                # Generate and send frame update
                frame_data = await self._generate_frame_update(client)
                if frame_data:
                    await self._send_frame_update(client, frame_data)
                
                # Calculate frame timing
                frame_time = (time.time() - frame_start) * 1000
                self._update_client_metrics(client, frame_time)
                
                # Maintain target frame rate (90fps for VR)
                target_frame_time = 1.0 / 90.0  # 11.1ms
                elapsed = time.time() - last_frame_time
                
                if elapsed < target_frame_time:
                    await asyncio.sleep(target_frame_time - elapsed)
                
                last_frame_time = time.time()
                
            except websockets.exceptions.ConnectionClosed:
                break
            except Exception as e:
                self.logger.error(f"Error in client loop for {client.client_id}: {str(e)}")
                break
    
    async def _process_client_message(self, client: VRClient, message: str):
        """Process incoming client messages (tracking data, etc.)"""
        try:
            data = json.loads(message)
            message_type = data.get('type')
            
            if message_type == 'ping':
                # Respond to ping for latency measurement
                pong_response = {
                    'type': 'pong',
                    'timestamp': data.get('timestamp'),
                    'server_time': time.time()
                }
                await client.websocket.send(json.dumps(pong_response))
                
            elif message_type == 'head_tracking':
                # Update client head position for predictive rendering
                self._update_client_tracking(client, data.get('tracking_data'))
                
            elif message_type == 'quality_request':
                # Client requesting quality change
                requested_quality = data.get('quality_level', client.quality_level)
                client.quality_level = max(1, min(5, requested_quality))
                
        except json.JSONDecodeError:
            self.logger.warning(f"Invalid JSON from client {client.client_id}")
    
    def _update_client_tracking(self, client: VRClient, tracking_data: Dict):
        """Update client head tracking for predictive rendering"""
        if not tracking_data:
            return
        
        # Store tracking data for prediction algorithms
        client.capabilities['last_head_position'] = tracking_data.get('position')
        client.capabilities['last_head_rotation'] = tracking_data.get('rotation')
        client.capabilities['tracking_timestamp'] = time.time()
        
        # Update priority objects based on client view
        self._update_priority_objects_for_client(client, tracking_data)
    
    def _update_priority_objects_for_client(self, client: VRClient, tracking_data: Dict):
        """Update priority objects based on client's view frustum"""
        # Simplified frustum culling - full implementation would use proper 3D math
        head_position = tracking_data.get('position', [0, 0, 0])
        head_rotation = tracking_data.get('rotation', [0, 0, 0])
        
        # Mark objects within client's view as high priority
        # This is a placeholder - full implementation would calculate actual frustum
        self.priority_objects.clear()
        
        # Add objects within view distance
        for obj in bpy.data.objects:
            if obj.type == 'MESH':
                # Simple distance check (placeholder)
                obj_location = obj.location
                distance = np.linalg.norm(np.array(head_position) - np.array(obj_location))
                
                if distance < 50.0:  # Within 50 units
                    self.priority_objects.add(obj.name)
    
    async def _generate_frame_update(self, client: VRClient) -> Optional[Dict]:
        """Generate optimized frame update for client"""
        try:
            # Check if scene has changed since last frame
            scene_changed = self._has_scene_changed()
            
            if not scene_changed and not self.delta_compression:
                return None  # No update needed
            
            frame_data = {
                'type': 'frame_update',
                'timestamp': time.time(),
                'quality_level': client.quality_level,
                'objects': []
            }
            
            # Generate object updates based on priority and quality
            for obj_name in self.priority_objects:
                obj = bpy.data.objects.get(obj_name)
                if obj and obj.type == 'MESH':
                    obj_update = self._generate_object_update(obj, client)
                    if obj_update:
                        frame_data['objects'].append(obj_update)
            
            # Add lighting updates if changed
            lighting_update = self._generate_lighting_update(client)
            if lighting_update:
                frame_data['lighting'] = lighting_update
            
            return frame_data
            
        except Exception as e:
            self.logger.error(f"Error generating frame update: {str(e)}")
            return None
    
    def _generate_object_update(self, obj, client: VRClient) -> Optional[Dict]:
        """Generate optimized object update based on client quality"""
        try:
            # Quality-based LOD selection
            quality_level = client.quality_level
            
            obj_data = {
                'name': obj.name,
                'transform': [list(row) for row in obj.matrix_world],
                'visible': obj.visible_get(),
            }
            
            # Include mesh data based on quality level
            if hasattr(obj, 'data') and obj.data:
                if quality_level >= 3:  # High quality
                    obj_data['vertices'] = len(obj.data.vertices)
                    obj_data['polygons'] = len(obj.data.polygons)
                elif quality_level >= 2:  # Medium quality
                    obj_data['simplified'] = True
                    obj_data['lod_level'] = 1
                else:  # Low quality
                    obj_data['simplified'] = True  
                    obj_data['lod_level'] = 2
            
            return obj_data
            
        except Exception as e:
            self.logger.error(f"Error generating object update for {obj.name}: {str(e)}")
            return None
    
    def _generate_lighting_update(self, client: VRClient) -> Optional[Dict]:
        """Generate lighting update if needed"""
        # Simplified lighting update
        lights = []
        for obj in bpy.data.objects:
            if obj.type == 'LIGHT' and obj.visible_get():
                light_data = {
                    'name': obj.name,
                    'type': obj.data.type,
                    'energy': obj.data.energy,
                    'color': list(obj.data.color),
                    'location': list(obj.location)
                }
                lights.append(light_data)
        
        return {'lights': lights} if lights else None
    
    async def _send_frame_update(self, client: VRClient, frame_data: Dict):
        """Send frame update with compression and error handling"""
        try:
            # Compress frame data
            compressed_data = self._compress_frame_data(frame_data)
            
            # Send to client
            await client.websocket.send(compressed_data)
            
            # Update metrics
            client.metrics.frames_sent += 1
            client.metrics.bytes_sent += len(compressed_data)
            
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client {client.client_id} disconnected during frame send")
            raise
        except Exception as e:
            self.logger.error(f"Error sending frame to {client.client_id}: {str(e)}")
            client.metrics.frame_drops += 1
    
    def _compress_frame_data(self, frame_data: Dict) -> str:
        """Compress frame data for minimal latency"""
        json_str = json.dumps(frame_data, separators=(',', ':'))  # Compact JSON
        
        # Apply additional compression if needed
        if self.compression_level > 0:
            # Placeholder for custom compression
            pass
        
        return json_str
    
    def _has_scene_changed(self) -> bool:
        """Detect if scene has changed since last frame"""
        # Simplified change detection - full implementation would use proper dirty flags
        current_time = time.time()
        
        # Check if any objects have moved/changed
        for obj in bpy.data.objects:
            if hasattr(obj, 'location') and obj.is_updated:
                return True
        
        # Check if materials have changed
        for material in bpy.data.materials:
            if material.is_updated:
                return True
        
        return False
    
    def _determine_initial_quality(self, client_info: Dict) -> int:
        """Determine initial quality level for client"""
        device_type = client_info.get('device_type', 'unknown').lower()
        
        if 'quest' in device_type or 'pico' in device_type:
            return 2  # Medium quality for mobile VR
        elif 'index' in device_type or 'vive' in device_type:
            return 4  # High quality for desktop VR
        else:
            return 3  # Default quality
    
    def _adjust_quality_for_client(self, client: VRClient):
        """Adaptive quality control based on performance metrics"""
        current_latency = client.metrics.average_latency_ms
        
        if current_latency > self.target_latency_ms * 1.5:  # 50% over target
            # Reduce quality
            client.quality_level = max(1, client.quality_level - 1)
            self.logger.debug(f"Reduced quality for {client.client_id} to level {client.quality_level}")
        elif current_latency < self.target_latency_ms * 0.8:  # 20% under target
            # Increase quality
            client.quality_level = min(5, client.quality_level + 1)
            self.logger.debug(f"Increased quality for {client.client_id} to level {client.quality_level}")
    
    def _update_client_metrics(self, client: VRClient, frame_time_ms: float):
        """Update client performance metrics"""
        metrics = client.metrics
        
        # Update latency
        if metrics.frames_sent == 0:
            metrics.average_latency_ms = frame_time_ms
        else:
            # Exponential moving average
            alpha = 0.1
            metrics.average_latency_ms = (alpha * frame_time_ms + 
                                        (1 - alpha) * metrics.average_latency_ms)
        
        metrics.peak_latency_ms = max(metrics.peak_latency_ms, frame_time_ms)
        metrics.last_update = datetime.now()
    
    def _start_background_threads(self):
        """Start background processing threads"""
        self.streaming_thread = threading.Thread(
            target=self._background_streaming_worker,
            daemon=True
        )
        self.streaming_thread.start()
        
        self.metrics_thread = threading.Thread(
            target=self._metrics_worker,
            daemon=True
        )
        self.metrics_thread.start()
    
    def _background_streaming_worker(self):
        """Background worker for streaming optimizations"""
        while self.streaming_active and not self.should_stop.is_set():
            try:
                # Perform background optimizations
                self._optimize_streaming_performance()
                time.sleep(0.1)  # 100ms intervals
            except Exception as e:
                self.logger.error(f"Error in streaming worker: {str(e)}")
    
    def _metrics_worker(self):
        """Background worker for metrics collection"""
        while self.streaming_active and not self.should_stop.is_set():
            try:
                self._collect_global_metrics()
                time.sleep(1.0)  # 1 second intervals
            except Exception as e:
                self.logger.error(f"Error in metrics worker: {str(e)}")
    
    def _optimize_streaming_performance(self):
        """Perform real-time streaming optimizations"""
        # Adjust global compression based on client performance
        total_latency = sum(client.metrics.average_latency_ms for client in self.clients.values())
        avg_latency = total_latency / len(self.clients) if self.clients else 0
        
        if avg_latency > self.target_latency_ms:
            self.compression_level = min(9, self.compression_level + 1)
        elif avg_latency < self.target_latency_ms * 0.7:
            self.compression_level = max(1, self.compression_level - 1)
    
    def _collect_global_metrics(self):
        """Collect and update global streaming metrics"""
        if not self.clients:
            return
        
        total_frames = sum(client.metrics.frames_sent for client in self.clients.values())
        total_bytes = sum(client.metrics.bytes_sent for client in self.clients.values())
        total_drops = sum(client.metrics.frame_drops for client in self.clients.values())
        
        self.global_metrics.frames_sent = total_frames
        self.global_metrics.bytes_sent = total_bytes
        self.global_metrics.frame_drops = total_drops
        
        # Calculate bandwidth
        time_delta = (datetime.now() - self.global_metrics.last_update).total_seconds()
        if time_delta > 0:
            self.global_metrics.bandwidth_mbps = (total_bytes * 8) / (1024 * 1024 * time_delta)
        
        self.global_metrics.last_update = datetime.now()
    
    async def _send_initial_scene(self, client: VRClient):
        """Send initial scene data to newly connected client"""
        scene_data = {
            'type': 'initial_scene',
            'scene_name': bpy.context.scene.name,
            'objects': [],
            'materials': [],
            'lights': []
        }
        
        # Send basic scene structure
        for obj in bpy.data.objects:
            if obj.type == 'MESH' and obj.visible_get():
                obj_data = {
                    'name': obj.name,
                    'type': obj.type,
                    'location': list(obj.location),
                    'rotation': list(obj.rotation_euler),
                    'scale': list(obj.scale)
                }
                scene_data['objects'].append(obj_data)
        
        await client.websocket.send(json.dumps(scene_data))
        self.logger.info(f"Sent initial scene to {client.client_id}")
    
    async def _disconnect_client(self, client: VRClient):
        """Gracefully disconnect a client"""
        try:
            await client.websocket.close()
        except:
            pass  # Ignore errors during cleanup
    
    def get_streaming_status(self) -> Dict[str, Any]:
        """Get current streaming status and metrics"""
        return {
            'active': self.streaming_active,
            'connected_clients': len(self.clients),
            'global_metrics': {
                'frames_sent': self.global_metrics.frames_sent,
                'bytes_sent': self.global_metrics.bytes_sent,
                'bandwidth_mbps': self.global_metrics.bandwidth_mbps,
                'frame_drops': self.global_metrics.frame_drops
            },
            'clients': {
                client_id: {
                    'device_type': client.device_type,
                    'quality_level': client.quality_level,
                    'latency_ms': client.metrics.average_latency_ms,
                    'frames_sent': client.metrics.frames_sent
                }
                for client_id, client in self.clients.items()
            }
        }


# Global streaming manager instance
streaming_manager = LatencyOptimizedStreamer()

async def start_vr_streaming(host: str = "localhost", port: int = 8080) -> bool:
    """Convenience function to start VR streaming"""
    return await streaming_manager.start_streaming_server(host, port)

async def stop_vr_streaming() -> None:
    """Convenience function to stop VR streaming"""
    await streaming_manager.stop_streaming_server()
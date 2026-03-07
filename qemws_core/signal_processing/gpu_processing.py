"""
GPU-Accelerated Processing
High-performance computing for QEMWS

This module provides GPU acceleration for compute-intensive
operations using PyTorch and optional CUDA support.

Accelerated operations:
- FFT-based processing
- Correlation and matched filtering  
- Image reconstruction
- Neural network inference

Reference:
QEMWS Document: "10^10 photon-pairs/sec processing" requires
GPU acceleration for real-time operation.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Callable, Any, Dict
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.SignalProcessing.GPU")

# Try to import GPU libraries
try:
    import torch
    TORCH_AVAILABLE = True
    CUDA_AVAILABLE = torch.cuda.is_available()
except ImportError:
    TORCH_AVAILABLE = False
    CUDA_AVAILABLE = False
    torch = None

try:
    import tensorflow as tf
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False
    tf = None


class DeviceType(Enum):
    """Compute device types"""
    CPU = "cpu"
    CUDA = "cuda"
    MPS = "mps"  # Apple Metal
    TPU = "tpu"


@dataclass
class GPUConfig:
    """GPU processing configuration"""
    device_type: DeviceType = DeviceType.CUDA if CUDA_AVAILABLE else DeviceType.CPU
    device_id: int = 0
    batch_size: int = 32
    precision: str = "float32"  # float16, float32, float64
    memory_fraction: float = 0.9
    enable_cudnn_benchmark: bool = True


@dataclass
class GPUPipeline:
    """GPU processing pipeline"""
    name: str
    operations: List[Callable] = field(default_factory=list)
    input_shape: Optional[tuple] = None
    output_shape: Optional[tuple] = None


class GPUProcessor:
    """
    GPU Processing Engine
    
    Provides GPU-accelerated computation for QEMWS signal
    processing with automatic fallback to CPU.
    
    Supports:
    - PyTorch (CUDA, MPS)
    - TensorFlow (GPU, TPU)
    - NumPy (CPU fallback)
    """
    
    def __init__(
        self,
        config: Optional[GPUConfig] = None,
        system_config: Optional[dict] = None
    ):
        self.config = config or GPUConfig()
        self.system_config = system_config or {}
        
        # Device setup
        self._device = None
        self._backend = None
        self._setup_device()
        
        # Processing pipelines
        self._pipelines: Dict[str, GPUPipeline] = {}
        
        # Statistics
        self._total_operations = 0
        self._total_bytes_processed = 0
        
        logger.info(f"GPU processor initialized: {self._backend} on {self.config.device_type.value}")
    
    def _setup_device(self):
        """Setup compute device"""
        if TORCH_AVAILABLE:
            self._backend = "pytorch"
            
            if self.config.device_type == DeviceType.CUDA and CUDA_AVAILABLE:
                self._device = torch.device(f"cuda:{self.config.device_id}")
                
                # Enable cuDNN benchmark for faster convolutions
                if self.config.enable_cudnn_benchmark:
                    torch.backends.cudnn.benchmark = True
                    
                # Memory management
                torch.cuda.set_per_process_memory_fraction(
                    self.config.memory_fraction,
                    self.config.device_id
                )
                
            elif self.config.device_type == DeviceType.MPS and hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
                self._device = torch.device("mps")
            else:
                self._device = torch.device("cpu")
                self.config.device_type = DeviceType.CPU
                
        elif TF_AVAILABLE:
            self._backend = "tensorflow"
            
            if self.config.device_type == DeviceType.CUDA:
                gpus = tf.config.list_physical_devices('GPU')
                if gpus:
                    tf.config.experimental.set_memory_growth(gpus[0], True)
                    self._device = f"/GPU:{self.config.device_id}"
                else:
                    self._device = "/CPU:0"
                    self.config.device_type = DeviceType.CPU
            else:
                self._device = "/CPU:0"
        else:
            self._backend = "numpy"
            self._device = None
            self.config.device_type = DeviceType.CPU
    
    def to_device(self, data: np.ndarray) -> Any:
        """
        Transfer data to GPU
        
        Args:
            data: NumPy array
            
        Returns:
            Device tensor/array
        """
        if self._backend == "pytorch":
            dtype = getattr(torch, self.config.precision)
            tensor = torch.from_numpy(data.astype(np.float32)).to(dtype).to(self._device)
            return tensor
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                return tf.constant(data)
        else:
            return data
    
    def to_numpy(self, data: Any) -> np.ndarray:
        """
        Transfer data back to CPU/NumPy
        
        Args:
            data: Device tensor
            
        Returns:
            NumPy array
        """
        if self._backend == "pytorch":
            if isinstance(data, torch.Tensor):
                return data.detach().cpu().numpy()
        elif self._backend == "tensorflow":
            if isinstance(data, tf.Tensor):
                return data.numpy()
        return np.asarray(data)
    
    def fft2(self, data: np.ndarray) -> np.ndarray:
        """
        GPU-accelerated 2D FFT
        
        Args:
            data: 2D input array
            
        Returns:
            FFT result
        """
        if self._backend == "pytorch":
            tensor = self.to_device(data)
            result = torch.fft.fft2(tensor)
            return self.to_numpy(result)
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                tensor = tf.cast(data, tf.complex64)
                result = tf.signal.fft2d(tensor)
                return result.numpy()
        else:
            return np.fft.fft2(data)
    
    def ifft2(self, data: np.ndarray) -> np.ndarray:
        """GPU-accelerated inverse 2D FFT"""
        if self._backend == "pytorch":
            tensor = self.to_device(data)
            result = torch.fft.ifft2(tensor)
            return self.to_numpy(result)
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                tensor = tf.cast(data, tf.complex64)
                result = tf.signal.ifft2d(tensor)
                return result.numpy()
        else:
            return np.fft.ifft2(data)
    
    def correlate2d(
        self,
        signal: np.ndarray,
        kernel: np.ndarray
    ) -> np.ndarray:
        """
        GPU-accelerated 2D correlation
        
        Uses FFT-based convolution for speed.
        """
        # Pad signal for full correlation
        pad_shape = (
            signal.shape[0] + kernel.shape[0] - 1,
            signal.shape[1] + kernel.shape[1] - 1
        )
        
        if self._backend == "pytorch":
            # Pad and FFT
            signal_padded = np.zeros(pad_shape, dtype=np.complex64)
            signal_padded[:signal.shape[0], :signal.shape[1]] = signal
            
            kernel_padded = np.zeros(pad_shape, dtype=np.complex64)
            kernel_padded[:kernel.shape[0], :kernel.shape[1]] = kernel[::-1, ::-1]  # Flip for correlation
            
            signal_fft = self.fft2(signal_padded)
            kernel_fft = self.fft2(kernel_padded)
            
            result = self.ifft2(signal_fft * np.conj(kernel_fft))
            return np.real(result)
        else:
            from scipy.signal import correlate2d
            return correlate2d(signal, kernel, mode='full')
    
    def matched_filter(
        self,
        signal: np.ndarray,
        template: np.ndarray
    ) -> np.ndarray:
        """
        GPU-accelerated matched filter
        
        Args:
            signal: Input signal
            template: Reference template
            
        Returns:
            Matched filter output
        """
        return self.correlate2d(signal, template)
    
    def batch_fft(
        self,
        batch: np.ndarray,
        axis: int = -1
    ) -> np.ndarray:
        """
        Batched FFT processing
        
        Args:
            batch: (batch, ...) array
            axis: FFT axis
            
        Returns:
            Batched FFT results
        """
        if self._backend == "pytorch":
            tensor = self.to_device(batch)
            result = torch.fft.fft(tensor, dim=axis)
            return self.to_numpy(result)
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                tensor = tf.cast(batch, tf.complex64)
                result = tf.signal.fft(tensor)
                return result.numpy()
        else:
            return np.fft.fft(batch, axis=axis)
    
    def matrix_multiply(
        self,
        a: np.ndarray,
        b: np.ndarray
    ) -> np.ndarray:
        """GPU-accelerated matrix multiplication"""
        if self._backend == "pytorch":
            a_t = self.to_device(a)
            b_t = self.to_device(b)
            result = torch.matmul(a_t, b_t)
            return self.to_numpy(result)
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                result = tf.matmul(a, b)
                return result.numpy()
        else:
            return np.matmul(a, b)
    
    def svd(
        self,
        matrix: np.ndarray,
        full_matrices: bool = False
    ) -> tuple:
        """GPU-accelerated SVD"""
        if self._backend == "pytorch":
            tensor = self.to_device(matrix)
            U, S, Vh = torch.linalg.svd(tensor, full_matrices=full_matrices)
            return self.to_numpy(U), self.to_numpy(S), self.to_numpy(Vh)
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                S, U, V = tf.linalg.svd(matrix, full_matrices=full_matrices)
                return U.numpy(), S.numpy(), tf.transpose(V).numpy()
        else:
            return np.linalg.svd(matrix, full_matrices=full_matrices)
    
    def convolve2d(
        self,
        image: np.ndarray,
        kernel: np.ndarray,
        padding: str = "same"
    ) -> np.ndarray:
        """GPU-accelerated 2D convolution"""
        if self._backend == "pytorch":
            # Add batch and channel dimensions
            image_t = self.to_device(image[None, None, ...])
            kernel_t = self.to_device(kernel[None, None, ...])
            
            if padding == "same":
                pad = (kernel.shape[0] // 2, kernel.shape[1] // 2)
                image_t = torch.nn.functional.pad(image_t, (pad[1], pad[1], pad[0], pad[0]))
            
            result = torch.nn.functional.conv2d(image_t, kernel_t)
            return self.to_numpy(result[0, 0])
        elif self._backend == "tensorflow":
            with tf.device(self._device):
                image_t = tf.reshape(image, [1, *image.shape, 1])
                kernel_t = tf.reshape(kernel, [*kernel.shape, 1, 1])
                result = tf.nn.conv2d(image_t, kernel_t, strides=1, padding=padding.upper())
                return result.numpy()[0, :, :, 0]
        else:
            from scipy.signal import convolve2d
            mode = 'same' if padding == 'same' else 'full'
            return convolve2d(image, kernel, mode=mode)
    
    def run_pipeline(
        self,
        pipeline_name: str,
        data: np.ndarray
    ) -> np.ndarray:
        """
        Run registered processing pipeline
        
        Args:
            pipeline_name: Name of registered pipeline
            data: Input data
            
        Returns:
            Processed data
        """
        if pipeline_name not in self._pipelines:
            raise ValueError(f"Unknown pipeline: {pipeline_name}")
        
        pipeline = self._pipelines[pipeline_name]
        
        result = data
        for op in pipeline.operations:
            result = op(result)
        
        return result
    
    def register_pipeline(
        self,
        name: str,
        operations: List[Callable],
        input_shape: Optional[tuple] = None
    ):
        """Register a processing pipeline"""
        self._pipelines[name] = GPUPipeline(
            name=name,
            operations=operations,
            input_shape=input_shape
        )
    
    def get_device_info(self) -> dict:
        """Get device information"""
        info = {
            'backend': self._backend,
            'device_type': self.config.device_type.value,
            'device': str(self._device)
        }
        
        if self._backend == "pytorch" and CUDA_AVAILABLE:
            info['cuda_device_name'] = torch.cuda.get_device_name(self.config.device_id)
            info['cuda_memory_total'] = torch.cuda.get_device_properties(self.config.device_id).total_memory
            info['cuda_memory_allocated'] = torch.cuda.memory_allocated(self.config.device_id)
        elif self._backend == "tensorflow" and TF_AVAILABLE:
            gpus = tf.config.list_physical_devices('GPU')
            info['tf_gpus'] = [gpu.name for gpu in gpus]
        
        return info
    
    def clear_cache(self):
        """Clear GPU memory cache"""
        if self._backend == "pytorch" and CUDA_AVAILABLE:
            torch.cuda.empty_cache()
        elif self._backend == "tensorflow":
            if TF_AVAILABLE:
                tf.keras.backend.clear_session()
    
    def synchronize(self):
        """Synchronize GPU operations"""
        if self._backend == "pytorch" and CUDA_AVAILABLE:
            torch.cuda.synchronize()
    
    def get_status(self) -> dict:
        """Get processor status"""
        status = {
            'backend': self._backend,
            'device_type': self.config.device_type.value,
            'total_operations': self._total_operations,
            'pipelines_registered': list(self._pipelines.keys())
        }
        
        status.update(self.get_device_info())
        return status

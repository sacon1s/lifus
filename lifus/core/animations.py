"""
Animation utilities for Lifus.
Provides smooth transitions and animations.
"""

from PySide6.QtCore import (
    QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
    QSequentialAnimationGroup, QVariantAnimation
)
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QColor


class AnimationManager:
    """Manages UI animations."""
    
    @staticmethod
    def fade_in(widget: QWidget, duration: int = 300) -> QPropertyAnimation:
        """Fade in animation."""
        animation = QPropertyAnimation(widget, b"windowOpacity")
        animation.setDuration(duration)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.InOutQuad)
        return animation
    
    @staticmethod
    def fade_out(widget: QWidget, duration: int = 300) -> QPropertyAnimation:
        """Fade out animation."""
        animation = QPropertyAnimation(widget, b"windowOpacity")
        animation.setDuration(duration)
        animation.setStartValue(1.0)
        animation.setEndValue(0.0)
        animation.setEasingCurve(QEasingCurve.InOutQuad)
        return animation
    
    @staticmethod
    def slide_in(widget: QWidget, direction: str = "left", duration: int = 300) -> QPropertyAnimation:
        """Slide in animation."""
        animation = QPropertyAnimation(widget, b"pos")
        animation.setDuration(duration)
        
        if direction == "left":
            start_x = -widget.width()
        elif direction == "right":
            start_x = widget.parent().width() if widget.parent() else 0
        elif direction == "top":
            start_x = widget.x()
            animation = QPropertyAnimation(widget, b"pos")
            animation.setDuration(duration)
            start_y = -widget.height()
            animation.setStartValue(QVariantAnimation())  # Will be set properly
            animation.setEndValue(widget.pos())
            animation.setEasingCurve(QEasingCurve.OutCubic)
            return animation
        else:  # bottom
            start_x = widget.x()
        
        animation.setStartValue(__import__('PySide6.QtCore', fromlist=['QPoint']).QPoint(start_x, widget.y()))
        animation.setEndValue(widget.pos())
        animation.setEasingCurve(QEasingCurve.OutCubic)
        return animation
    
    @staticmethod
    def pulse(widget: QWidget, duration: int = 1000) -> QSequentialAnimationGroup:
        """Pulse animation (scale up and down)."""
        group = QSequentialAnimationGroup()
        
        # Scale up
        up = QPropertyAnimation(widget, b"geometry")
        up.setDuration(duration // 2)
        up.setEasingCurve(QEasingCurve.InOutQuad)
        
        # Scale down
        down = QPropertyAnimation(widget, b"geometry")
        down.setDuration(duration // 2)
        down.setEasingCurve(QEasingCurve.InOutQuad)
        
        group.addAnimation(up)
        group.addAnimation(down)
        return group
    
    @staticmethod
    def color_transition(
        widget: QWidget,
        property_name: bytes,
        start_color: QColor,
        end_color: QColor,
        duration: int = 500
    ) -> QVariantAnimation:
        """Color transition animation."""
        animation = QVariantAnimation()
        animation.setDuration(duration)
        animation.setStartValue(start_color)
        animation.setEndValue(end_color)
        animation.setEasingCurve(QEasingCurve.InOutQuad)
        
        animation.valueChanged.connect(
            lambda value: widget.setStyleSheet(
                f"{property_name.decode()}: {value.name()};"
            )
        )
        
        return animation
    
    @staticmethod
    def progress_bars_animation(progress_bar, duration: int = 2000) -> QPropertyAnimation:
        """Animated progress bar fill."""
        animation = QPropertyAnimation(progress_bar, b"value")
        animation.setDuration(duration)
        animation.setStartValue(0)
        animation.setEndValue(100)
        animation.setEasingCurve(QEasingCurve.OutQuad)
        return animation

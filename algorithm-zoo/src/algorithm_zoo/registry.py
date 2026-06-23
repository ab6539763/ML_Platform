"""算法注册中心。"""

from typing import Any, Type

from algorithm_zoo.base import BaseAlgorithm

# 全局算法注册表
_REGISTRY: dict[str, Type[BaseAlgorithm]] = {}


def register_algorithm(
    name: str,
    display_name: str,
    category: str,
    framework: str,
    description: str = "",
):
    """装饰器：注册算法到全局注册表。"""

    def decorator(cls: Type[BaseAlgorithm]) -> Type[BaseAlgorithm]:
        cls.name = name
        cls.display_name = display_name
        cls.category = category
        cls.framework = framework
        cls.description = description
        _REGISTRY[name] = cls
        return cls

    return decorator


class AlgorithmRegistry:
    """算法注册表操作类。"""

    @staticmethod
    def list() -> list[dict[str, Any]]:
        """列出所有已注册算法元信息。"""
        result = []
        for name, cls in _REGISTRY.items():
            instance = cls()
            result.append(
                {
                    "name": name,
                    "display_name": cls.display_name,
                    "category": cls.category,
                    "framework": cls.framework,
                    "description": cls.description,
                    "parameter_schema": instance.get_parameter_schema(),
                }
            )
        return result

    @staticmethod
    def get(name: str, params: dict[str, Any] | None = None) -> BaseAlgorithm:
        """按名称实例化算法。"""
        if name not in _REGISTRY:
            raise KeyError(f"算法未注册: {name}")
        return _REGISTRY[name](params=params)


def get_algorithm(name: str, params: dict[str, Any] | None = None) -> BaseAlgorithm:
    """获取算法实例。"""
    return AlgorithmRegistry.get(name, params)


def list_algorithms() -> list[dict[str, Any]]:
    """列出所有算法。"""
    return AlgorithmRegistry.list()


# 触发算法模块导入以完成注册
def _auto_discover() -> None:
    import algorithm_zoo.classic.ensemble  # noqa: F401
    import algorithm_zoo.classic.linear  # noqa: F401
    import algorithm_zoo.classic.tree  # noqa: F401
    import algorithm_zoo.neural.mlp  # noqa: F401


_auto_discover()

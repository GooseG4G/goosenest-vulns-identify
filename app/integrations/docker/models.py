from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from .enums import DockerContainerState, DockerMountType


class DockerContainer(BaseModel):
    id: str = Field(
        ...,
        alias="ID",
        description="Container identifier",
    )

    name: str = Field(
        ...,
        alias="Names",
        description="Container name",
    )

    state: DockerContainerState = Field(
        ...,
        alias="State",
        description="Container state",
    )


class DockerContainerConfig(BaseModel):
    image: str = Field(
        ...,
        alias="Image",
        description="Container image reference",
    )

    environment: Optional[List[str]] = Field(
        default=None,
        alias="Env",
        description="Container environment variables",
    )


class DockerContainerMount(BaseModel):
    type: DockerMountType = Field(
        ...,
        alias="Type",
        description="Mount type",
    )

    source: str = Field(
        ...,
        alias="Source",
        description="Mount source on the host",
    )

    destination: str = Field(
        ...,
        alias="Destination",
        description="Mount path inside the container",
    )

    writable: bool = Field(
        ...,
        alias="RW",
        description="Whether the mount allows writing",
    )


class DockerContainerPortBinding(BaseModel):
    host_ip: str = Field(
        ...,
        alias="HostIp",
        description="Host binding address",
    )

    host_port: str = Field(
        ...,
        alias="HostPort",
        description="Published host port",
    )


class DockerContainerNetworkSettings(BaseModel):
    ports: Optional[Dict[str, Optional[List[DockerContainerPortBinding]]]] = Field(
        default=None,
        alias="Ports",
        description="Port bindings by container port and protocol",
    )


class DockerContainerInspect(BaseModel):
    id: str = Field(
        ...,
        alias="Id",
        description="Container identifier",
    )

    image: str = Field(
        ...,
        alias="Image",
        description="Container image identifier",
    )

    config: DockerContainerConfig = Field(
        ...,
        alias="Config",
        description="Container configuration",
    )

    mounts: List[DockerContainerMount] = Field(
        default_factory=list,
        alias="Mounts",
        description="Container mounts",
    )

    network: DockerContainerNetworkSettings = Field(
        ...,
        alias="NetworkSettings",
        description="Container network settings",
    )

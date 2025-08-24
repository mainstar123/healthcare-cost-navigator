import json
import logging
from typing import Iterator, Tuple

import pika
from bytewax.inputs import DynamicSource, StatelessSourcePartition

logger = logging.getLogger(__name__)

class RabbitMQSource(DynamicSource):
    """RabbitMQ source for Bytewax dataflow."""
    
    def __init__(self, host: str, user: str, password: str, queue: str):
        self.host = host
        self.user = user
        self.password = password
        self.queue = queue

    def build(self, worker_index: int, worker_count: int) -> "RabbitMQSourcePartition":
        """Build a partition for this source."""
        return RabbitMQSourcePartition(
            host=self.host,
            user=self.user,
            password=self.password,
            queue=self.queue
        )

class RabbitMQSourcePartition(StatelessSourcePartition):
    """RabbitMQ source partition."""
    
    def __init__(self, host: str, user: str, password: str, queue: str):
        self.host = host
        self.user = user
        self.password = password
        self.queue = queue
        self.connection = None
        self.channel = None
        self._setup_connection()

    def _setup_connection(self):
        """Setup RabbitMQ connection."""
        try:
            credentials = pika.PlainCredentials(self.user, self.password)
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=self.host, credentials=credentials)
            )
            self.channel = self.connection.channel()
            self.channel.queue_declare(queue=self.queue, durable=True)
            logger.info(f"Connected to RabbitMQ queue: {self.queue}")
        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    def next_batch(self) -> Iterator[Tuple[str, str]]:
        """Get next batch of messages from RabbitMQ."""
        try:
            # Get a single message
            method_frame, header_frame, body = self.channel.basic_get(queue=self.queue)
            
            if method_frame:
                # Acknowledge the message
                self.channel.basic_ack(delivery_tag=method_frame.delivery_tag)
                
                # Return the message with a key
                message = body.decode('utf-8')
                yield (f"msg_{method_frame.delivery_tag}", message)
                
        except Exception as e:
            logger.error(f"Error reading from RabbitMQ: {e}")
            # Reconnect if connection is lost
            self._setup_connection()

    def close(self):
        """Close the RabbitMQ connection."""
        if self.connection and not self.connection.is_closed:
            self.connection.close()

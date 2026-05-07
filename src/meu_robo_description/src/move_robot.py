#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
import math

class NavegadorAutonomo(Node):
    def __init__(self):
        super().__init__('move_robot')
        self.publisher_ = self.create_publisher(Twist, '/cmd_vel', 10)
        
        self.subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10)
            
        self.twist_msg = Twist()
        self.recebeu_dado = False
        self.estado_atual = ""
        
        self.esta_girando_para_emergencia = False
        self.direcao_giro = 0.0 
        
        self.get_logger().info('Piloto ativado: Compensando o corpo cilíndrico do robô!')

    def scan_callback(self, msg):
        if not self.recebeu_dado:
            self.recebeu_dado = True
            
        dist_frente = []
        dist_esquerda = []
        dist_direita = []
        
        for i, r in enumerate(msg.ranges):
            if math.isinf(r) or math.isnan(r) or r < 0.05:
                r = 10.0
                
            angulo = msg.angle_min + i * msg.angle_increment
            angulo = math.atan2(math.sin(angulo), math.cos(angulo))
            
            # Ajuste de setores
            if -0.45 < angulo < 0.45:
                dist_frente.append(r)
            elif 0.45 <= angulo < 1.5:
                dist_esquerda.append(r)
            elif -1.5 < angulo <= -0.45:
                dist_direita.append(r)

        frente = min(dist_frente) if dist_frente else 10.0
        esquerda = min(dist_esquerda) if dist_esquerda else 10.0
        direita = min(dist_direita) if dist_direita else 10.0

        novo_estado = ""

        # ==========================================================
        # NOVO AJUSTE: LEVANDO EM CONTA O TAMANHO DO CILINDRO
        # ==========================================================
        # Aumentamos as distâncias considerando que o centro do robô
        # está longe da borda dele. Se o robô tiver uns 20cm de raio,
        # agora ele vai agir BEM antes de encostar.
        
        distancia_gatilho_bloqueio = 0.75  # Antes era 0.60
        distancia_gatilho_seguranca = 0.85 # Antes era 0.70
        distancia_emergencia = 0.35        # Antes era 0.22 (ré)
        distancia_ombros = 0.45            # Antes era 0.35 (laterais)

        # PRIORIDADE 0: RÉ DE EMERGÊNCIA
        if frente < distancia_emergencia:
            self.twist_msg.linear.x = -0.25 
            self.twist_msg.angular.z = 0.0
            novo_estado = "EMERGÊNCIA! Cilindro muito perto, dando RÉ..."
            self.esta_girando_para_emergencia = False 
            
        # PRIORIDADE 1: Travamento de curva
        elif frente < distancia_gatilho_bloqueio or self.esta_girando_para_emergencia:
            if not self.esta_girando_para_emergencia:
                self.esta_girando_para_emergencia = True
                if esquerda > direita:
                    self.direcao_giro = 1.0 
                else:
                    self.direcao_giro = -1.0 

            self.twist_msg.linear.x = 0.0
            self.twist_msg.angular.z = 0.8 * self.direcao_giro 
            novo_estado = f"BLOQUEADO! Girando {'ESQUERDA' if self.direcao_giro > 0 else 'DIREITA'}"

            if frente > distancia_gatilho_seguranca:
                self.esta_girando_para_emergencia = False
                self.direcao_giro = 0.0
                
        # PRIORIDADE 2: Correção lateral (Não bater a "barriga" do cilindro)
        elif esquerda < distancia_ombros:
            self.twist_msg.linear.x = 0.2
            self.twist_msg.angular.z = -0.6 
            novo_estado = "Perto da ESQUERDA. Afastando o cilindro..."
            
        elif direita < distancia_ombros:
            self.twist_msg.linear.x = 0.2
            self.twist_msg.angular.z = 0.6 
            novo_estado = "Perto da DIREITA. Afastando o cilindro..."
            
        # PRIORIDADE 3: Acelera
        else:
            self.twist_msg.linear.x = 0.4
            self.twist_msg.angular.z = 0.0
            novo_estado = "Pista livre! Indo reto"

        if novo_estado != self.estado_atual:
            self.get_logger().info(f"{novo_estado} | Dist Frente: {frente:.2f}m")
            self.estado_atual = novo_estado

        self.publisher_.publish(self.twist_msg)

def main(args=None):
    rclpy.init(args=args)
    node = NavegadorAutonomo()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
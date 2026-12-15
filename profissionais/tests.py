from datetime import timedelta

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from consultas.models import Consulta
from profissionais.models import Profissional

User = get_user_model()


def dados_profissional(**alteracoes):
    """Dados válidos (e fictícios) de um profissional. Dá pra sobrescrever campos."""
    dados = {
        "nome_social": "Ana Souza",
        "profissao": "Psicóloga",
        "logradouro": "Rua das Flores, 100",
        "complemento": "Sala 2",
        "bairro": "Boa Vista",
        "cidade": "Recife",
        "uf": "PE",
        "cep": "50050000",
        "email": "ana@exemplo.com",
        "telefone": "81999990000",
    }
    dados.update(alteracoes)
    return dados


class ProfissionalAPITest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="SenhaForte!123")
        self.client.force_authenticate(user=self.user)
        self.lista_url = reverse("profissional-list")

    def criar_profissional(self, **alteracoes):
        return Profissional.objects.create(**dados_profissional(**alteracoes))

    # ---------------- CRUD ----------------

    def test_criar_profissional(self):
        resposta = self.client.post(self.lista_url, dados_profissional(), format="json")

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Profissional.objects.count(), 1)
        self.assertEqual(resposta.data["nome_social"], "Ana Souza")

    def test_listar_profissionais(self):
        self.criar_profissional()
        self.criar_profissional(nome_social="Bia Lima", email="bia@exemplo.com")

        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 2)

    def test_detalhar_profissional(self):
        profissional = self.criar_profissional()
        url = reverse("profissional-detail", args=[profissional.id])

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["email"], "ana@exemplo.com")

    def test_atualizar_profissional(self):
        profissional = self.criar_profissional()
        url = reverse("profissional-detail", args=[profissional.id])

        resposta = self.client.patch(url, {"cidade": "Olinda"}, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        profissional.refresh_from_db()
        self.assertEqual(profissional.cidade, "Olinda")

    def test_excluir_profissional(self):
        profissional = self.criar_profissional()
        url = reverse("profissional-detail", args=[profissional.id])

        resposta = self.client.delete(url)

        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Profissional.objects.exists())

    def test_profissional_inexistente_retorna_404(self):
        url = reverse("profissional-detail", args=[9999])

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    # ---------------- Regras de negócio ----------------

    def test_nao_exclui_profissional_com_consultas(self):
        profissional = self.criar_profissional()
        Consulta.objects.create(
            profissional=profissional,
            data_hora=timezone.now() + timedelta(days=1),
        )
        url = reverse("profissional-detail", args=[profissional.id])

        resposta = self.client.delete(url)

        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Profissional.objects.filter(id=profissional.id).exists())

    def test_buscar_consultas_do_profissional(self):
        ana = self.criar_profissional()
        bia = self.criar_profissional(nome_social="Bia Lima", email="bia@exemplo.com")
        amanha = timezone.now() + timedelta(days=1)
        Consulta.objects.create(profissional=ana, data_hora=amanha)
        Consulta.objects.create(profissional=bia, data_hora=amanha)
        url = reverse("profissional-consultas", args=[ana.id])

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resposta.data), 1)
        self.assertEqual(resposta.data[0]["profissional"], ana.id)

    def test_buscar_consultas_de_profissional_inexistente_retorna_404(self):
        url = reverse("profissional-consultas", args=[9999])

        resposta = self.client.get(url)

        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    # ---------------- Validação e sanitização ----------------

    def test_campos_obrigatorios_ausentes_retorna_400(self):
        resposta = self.client.post(self.lista_url, {}, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("nome_social", resposta.data)
        self.assertIn("email", resposta.data)

    def test_cep_invalido_retorna_400(self):
        resposta = self.client.post(
            self.lista_url, dados_profissional(cep="123"), format="json"
        )

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cep", resposta.data)

    def test_email_duplicado_ignora_maiusculas(self):
        self.criar_profissional(email="ana@exemplo.com")

        resposta = self.client.post(
            self.lista_url, dados_profissional(email="ANA@Exemplo.com"), format="json"
        )

        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", resposta.data)

    def test_sanitiza_dados_de_entrada(self):
        dados = dados_profissional(
            nome_social="<b>Ana</b>   Souza",
            uf="pe",
            cep="50050-000",
            telefone="(81) 99999-0000",
        )

        resposta = self.client.post(self.lista_url, dados, format="json")

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data["nome_social"], "Ana Souza")
        self.assertEqual(resposta.data["uf"], "PE")
        self.assertEqual(resposta.data["cep"], "50050000")
        self.assertEqual(resposta.data["telefone"], "81999990000")

    def test_tentativa_de_sql_injection_e_salva_como_texto(self):
        nome_malicioso = "Robert'); DROP TABLE profissionais_profissional;--"

        resposta = self.client.post(
            self.lista_url, dados_profissional(nome_social=nome_malicioso), format="json"
        )

        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        # A tabela continua existindo e o texto foi salvo como dado comum
        self.assertEqual(Profissional.objects.count(), 1)
        self.assertEqual(Profissional.objects.get().nome_social, nome_malicioso)


class AutenticacaoTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="SenhaForte!123")
        self.lista_url = reverse("profissional-list")
        self.token_url = reverse("token_obtain_pair")

    def test_sem_token_retorna_401(self):
        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_invalido_retorna_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer token-falso")

        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_com_senha_errada_retorna_401(self):
        resposta = self.client.post(
            self.token_url,
            {"username": "tester", "password": "senha-errada"},
            format="json",
        )

        self.assertEqual(resposta.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_obter_token_e_acessar_api(self):
        resposta = self.client.post(
            self.token_url,
            {"username": "tester", "password": "SenhaForte!123"},
            format="json",
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertIn("access", resposta.data)
        self.assertIn("refresh", resposta.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resposta.data['access']}")
        resposta = self.client.get(self.lista_url)

        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
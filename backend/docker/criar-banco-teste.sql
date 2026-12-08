-- Roda só na primeira vez que o container sobe (volume vazio).
-- Banco separado para os testes: eles apagam e recriam o schema toda vez.
CREATE DATABASE trilha_social_teste OWNER trilha;

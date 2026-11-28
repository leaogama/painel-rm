/* ============================================================================
   EVENTOS DA VIRADA — divisor 220 (1ª quinzena) e 210 (2ª quinzena)
   ----------------------------------------------------------------------------
   Por que isto existe:
     Um evento único de hora extra usa a jornada do CADASTRO como divisor para
     o MÊS INTEIRO. Ele não consegue dividir 15 dias por 220 e 15 por 210.
     A TOTVS orienta criar evento específico para a 1ª quinzena.
     Este script cria o par de eventos (A ÷220 / B ÷210) por verba.

   A FÓRMULA
     O RM não calcula hora extra nesta base porque o evento não tem fórmula.
     A fórmula criada aqui usa divisor FIXO, explícito no texto:
        A:  (HR('9101') / 60) * (RC / 220) * 1.5
        B:  (HR('9102') / 60) * (RC / 210) * 1.5
     onde  HR('codigo') = minutos lançados no evento
           RC          = salário nominal
           220 / 210   = divisor da quinzena  ← o ponto central do teste

   O QUE É CRIADO
     GFORMULA (aplicação P) — as fórmulas
     PEVENTO               — os eventos que o cliente vai lançar
   Nada existente é alterado: os códigos 91xx estavam livres.

   COMO RODAR
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_eventos_virada.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_eventos_virada.sql -v COMMIT=1
   DESFAZER: remover_eventos_virada.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

PRINT '--- 0) os codigos 91xx estao livres? (tem que dar 0) ---';
SELECT 'PEVENTO 91xx' AS onde, COUNT(*) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'GFORMULA 91xx', COUNT(*) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) FÓRMULAS — GFORMULA, aplicação P (RM Labore)
      Numeração:
        9110/9111  HE 50%   A/B
        9120/9121  HE 100%  A/B
        9130/9131  Adicional noturno A/B
        9140/9141  DSR sobre variáveis A/B
-------------------------------------------------------------------------- */
INSERT INTO GFORMULA (CODCOLIGADA, APLICACAO, CODIGO, TITULO, CRITICAGLOBAL, INDSELECAO,
                      CODTIPO, LINGUAGEM, ULTALTUSUARIO, ULTALTDATA, TEXTO)
VALUES
  (@COL,'P','9110','HE 50% - 1a QUINZENA (DIV 220)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9101'') / 60) * (RC / 220) * 1.5'),
  (@COL,'P','9111','HE 50% - 2a QUINZENA (DIV 210)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9102'') / 60) * (RC / 210) * 1.5'),
  (@COL,'P','9120','HE 100% - 1a QUINZENA (DIV 220)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9103'') / 60) * (RC / 220) * 2'),
  (@COL,'P','9121','HE 100% - 2a QUINZENA (DIV 210)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9104'') / 60) * (RC / 210) * 2'),
  (@COL,'P','9130','ADIC NOTURNO - 1a QUINZENA (DIV 220)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9105'') / 60) * (RC / 220) * 0.20'),
  (@COL,'P','9131','ADIC NOTURNO - 2a QUINZENA (DIV 210)',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''9106'') / 60) * (RC / 210) * 0.20'),
  -- DSR: soma as variáveis calculadas da quinzena, divide pelos dias úteis
  --      do período e multiplica pelos repousos. A = 13 úteis / 2 repousos;
  --      B = 11 úteis / 5 repousos (calendário de dezembro/2026).
  (@COL,'P','9140','DSR S/ VARIAVEIS - 1a QUINZENA',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''9101'') + C(''9103'') + C(''9105'')) / 13 * 2'),
  (@COL,'P','9141','DSR S/ VARIAVEIS - 2a QUINZENA',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''9102'') + C(''9104'') + C(''9106'')) / 11 * 5');
PRINT '1) fórmulas em GFORMULA: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) EVENTOS — PEVENTO
      Prioridade crescente: HE/ADN calculam primeiro, DSR depois.
      Incidências copiadas dos eventos equivalentes que já existem na base.
-------------------------------------------------------------------------- */
INSERT INTO PEVENTO (CODCOLIGADA, CODIGO, DESCRICAO, CODIGOCALCULO, PRIORIDADE,
                     FORMULAVALOR, INCINSS, INCDSR, INCFGTS, INCSALARIO)
VALUES
  -- HE 50%
  (@COL,'9101','HE 50% - 1a QUINZENA (DIV 220)',0,1,'9110',1,1,1,0),
  (@COL,'9102','HE 50% - 2a QUINZENA (DIV 210)',0,1,'9111',1,1,1,0),
  -- HE 100%
  (@COL,'9103','HE 100% - 1a QUINZENA (DIV 220)',0,2,'9120',1,1,1,0),
  (@COL,'9104','HE 100% - 2a QUINZENA (DIV 210)',0,2,'9121',1,1,1,0),
  -- Adicional noturno
  (@COL,'9105','ADIC NOTURNO - 1a QUINZENA (DIV 220)',0,3,'9130',1,0,1,0),
  (@COL,'9106','ADIC NOTURNO - 2a QUINZENA (DIV 210)',0,3,'9131',1,0,1,0),
  -- DSR sobre variáveis (prioridade maior: depende dos anteriores)
  (@COL,'9107','DSR S/ VARIAVEIS - 1a QUINZENA',0,10,'9140',1,0,1,0),
  (@COL,'9108','DSR S/ VARIAVEIS - 2a QUINZENA',0,10,'9141',1,0,1,0);
PRINT '2) eventos em PEVENTO: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) CONFERÊNCIA — o que ficou gravado
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 3) eventos criados, com a fórmula que cada um usa ---';
SELECT RTRIM(E.CODIGO) AS EVENTO, LEFT(RTRIM(E.DESCRICAO),40) AS DESCRICAO,
       E.PRIORIDADE AS PRIO, RTRIM(E.FORMULAVALOR) AS FORMULA,
       LEFT(REPLACE(CAST(F.TEXTO AS varchar(200)),CHAR(13),' '),64) AS CALCULO
  FROM PEVENTO E
  LEFT JOIN GFORMULA F ON F.CODCOLIGADA=E.CODCOLIGADA AND F.APLICACAO='P' AND F.CODIGO=E.FORMULAVALOR
 WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '91%'
 ORDER BY E.CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — eventos e fórmulas da virada criados.';
    PRINT '>>> O RM vai compilar as fórmulas na primeira execução do cálculo.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi gravado. Use -v COMMIT=1.';
END

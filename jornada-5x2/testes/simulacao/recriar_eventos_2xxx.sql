/* ============================================================================
   RECRIAÇÃO — só a 2ª quinzena, na faixa 2xxx
   ----------------------------------------------------------------------------
   DECISÃO (operador, 28/11): a 1ª quinzena NÃO tem evento novo. Ela usa os
   eventos tradicionais que já existem (0082 / 0083 / 0155 / 0102) e neles não
   se mexe. Só a 2ª quinzena, a partir de 16/12/2026, entra com evento próprio
   de divisor 210.

   O QUE ESTE SCRIPT FAZ
     1. cria as 4 fórmulas novas (2110..2113) com divisor 210 fixo
     2. cria os 4 eventos novos (2101..2104), descrição terminando em "210h"
     3. aponta o movimento já lançado:
          1ª quinzena (até 15/12)  -> eventos TRADICIONAIS
          2ª quinzena (16/12 diante) -> eventos NOVOS 2xxx
     4. apaga os 8 eventos 91xx que eu havia criado
     5. apaga as 8 fórmulas 91xx

   NUMERAÇÃO — por que 2101..2104 e não 2102..2108
     A faixa 2xxx estava livre nas duas tabelas (a base tem 305 eventos 0xxx e
     11 em 9xxx). Numeração sequencial: quem abrir a tela vê 2101, 2102, 2103,
     2104 sem buraco. Se algum dia for preciso evento de 1ª quinzena, entra numa
     faixa separada (2201..) sem renumerar o que já existe.

   DESCRIÇÃO — cabe em varchar(80) com folga:
     "HE 50% 2a QUINZENA 210h"                 23 chars
     "HE 100% 2a QUINZENA 210h"                24
     "ADN 2a QUINZENA 210h"                    20
     "DSR S/ VARIAVEIS 2a QUINZENA 210h"       32

   COMO RODAR  (sem -v o script PARA)
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i recriar_eventos_2xxx.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i recriar_eventos_2xxx.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   0) PONTO DE PARTIDA
-------------------------------------------------------------------------- */
PRINT '--- 0) estado antes ---';
SELECT 'eventos 91xx (a remover)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx (a remover)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'eventos 21xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '21%'
UNION ALL SELECT 'formulas 21xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '21%';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) FÓRMULAS NOVAS — divisor 210 escrito, não lido do cadastro
      HR('2101') = minutos lançados no evento 2101
      RC         = salário nominal
-------------------------------------------------------------------------- */
INSERT INTO GFORMULA (CODCOLIGADA, APLICACAO, CODIGO, TITULO, CRITICAGLOBAL, INDSELECAO,
                      CODTIPO, LINGUAGEM, ULTALTUSUARIO, ULTALTDATA, TEXTO)
VALUES
  (@COL,'P','2110','HE 50% 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2101'') / 60) * (RC / 210) * 1.5'),
  (@COL,'P','2111','HE 100% 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2102'') / 60) * (RC / 210) * 2'),
  (@COL,'P','2112','ADN 2a QUINZENA 210h',0,0,1,0,'rmlabore',GETDATE(),
   '(HR(''2103'') / 60) * (RC / 210) * 0.20'),
  -- DSR sobre variáveis da 2ª quinzena: 11 dias úteis / 5 repousos (dez/2026)
  (@COL,'P','2113','DSR S/ VARIAVEIS 2a QUINZENA',0,0,1,0,'rmlabore',GETDATE(),
   '(C(''2101'') + C(''2102'') + C(''2103'')) / 11 * 5');
PRINT '1) fórmulas criadas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) EVENTOS NOVOS — tipo P (Provento), igual aos originais da base
      INCINSS=1, INCINSS/DSR/FGTS conforme o evento tradicional equivalente
-------------------------------------------------------------------------- */
INSERT INTO PEVENTO (CODCOLIGADA, CODIGO, DESCRICAO, CODIGOCALCULO, PRIORIDADE,
                     FORMULAVALOR, PROVDESCBASE, INCINSS, INCDSR, INCFGTS, INCSALARIO, INATIVO)
VALUES
  -- HE 50%: INCDSR=1 (entra na base do DSR), igual ao 0082
  (@COL,'2101','HE 50% 2a QUINZENA 210h',  0,1,'2110','P',1,1,1,0,0),
  -- HE 100%: INCDSR=1, igual ao 0083
  (@COL,'2102','HE 100% 2a QUINZENA 210h', 0,2,'2111','P',1,1,1,0,0),
  -- ADN: INCDSR=0, igual ao 0155
  (@COL,'2103','ADN 2a QUINZENA 210h',     0,3,'2112','P',1,0,1,0,0),
  -- DSR: INCDSR=0, igual ao 0102
  (@COL,'2104','DSR S/ VARIAVEIS 2a QUINZENA 210h',0,10,'2113','P',1,0,1,0,0);
PRINT '2) eventos criados: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) MOVIMENTO — o que já estava lançado vai para o evento definitivo
      1ª quinzena  -> tradicionais (0082/0083/0155/0102)
      2ª quinzena  -> novos 2xxx
-------------------------------------------------------------------------- */
UPDATE AMOVFUNDIA SET CODEVE = CASE CODEVE
    WHEN '9101' THEN '0082'   -- HE 50%  1a -> tradicional
    WHEN '9103' THEN '0083'   -- HE 100% 1a -> tradicional
    WHEN '9105' THEN '0155'   -- ADN     1a -> tradicional
    WHEN '9107' THEN '0102'   -- DSR     1a -> tradicional
    WHEN '9102' THEN '2101'   -- HE 50%  2a -> novo
    WHEN '9104' THEN '2102'   -- HE 100% 2a -> novo
    WHEN '9106' THEN '2103'   -- ADN     2a -> novo
    WHEN '9108' THEN '2104'   -- DSR     2a -> novo
    END
 WHERE CODCOLIGADA=@COL AND CODEVE LIKE '91%';
PRINT '3a) ponto remapeado: ' + CAST(@@ROWCOUNT AS varchar);

UPDATE PFFINANC SET CODEVENTO = CASE CODEVENTO
    WHEN '9101' THEN '0082'
    WHEN '9103' THEN '0083'
    WHEN '9105' THEN '0155'
    WHEN '9107' THEN '0102'
    WHEN '9102' THEN '2101'
    WHEN '9104' THEN '2102'
    WHEN '9106' THEN '2103'
    WHEN '9108' THEN '2104'
    END
 WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '91%';
PRINT '3b) ficha remapeada: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   4) E 5) REMOVE O QUE EU HAVIA CRIADO
-------------------------------------------------------------------------- */
DELETE FROM PEVENTO  WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%';
PRINT '4) eventos 91xx removidos: ' + CAST(@@ROWCOUNT AS varchar);

DELETE FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%';
PRINT '5) fórmulas 91xx removidas: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   6) CONFERÊNCIA
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 6) estado depois ---';
SELECT 'eventos 91xx (deve ser 0)' AS item, CAST(COUNT(*) AS varchar) AS n FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%'
UNION ALL SELECT 'formulas 91xx (deve ser 0)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '91%'
UNION ALL SELECT 'eventos 21xx (deve ser 4)', CAST(COUNT(*) AS varchar) FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '21%'
UNION ALL SELECT 'formulas 21xx (deve ser 4)', CAST(COUNT(*) AS varchar) FROM GFORMULA WHERE CODCOLIGADA=@COL AND APLICACAO='P' AND CODIGO LIKE '21%'
UNION ALL SELECT 'ficha em 21xx', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND CODEVENTO LIKE '21%'
UNION ALL SELECT 'ficha em tradicional', CAST(COUNT(*) AS varchar) FROM PFFINANC WHERE CODCOLIGADA=@COL AND ANOCOMP=2026 AND MESCOMP=12 AND CODEVENTO IN ('0082','0083','0155','0102')
UNION ALL SELECT 'ponto em 21xx', CAST(COUNT(*) AS varchar) FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND CODEVE LIKE '21%';

PRINT '';
PRINT '--- os 4 eventos novos, com a fórmula ---';
SELECT RTRIM(E.CODIGO) AS COD, RTRIM(E.DESCRICAO) AS DESCRICAO,
       LEN(RTRIM(E.DESCRICAO)) AS TAM, CAST(E.PROVDESCBASE AS varchar(2)) AS TIPO,
       E.PRIORIDADE AS PRIO, RTRIM(E.FORMULAVALOR) AS FORM,
       LEFT(REPLACE(CAST(F.TEXTO AS varchar(200)),CHAR(13),' '),58) AS CALCULO
  FROM PEVENTO E
  LEFT JOIN GFORMULA F ON F.CODCOLIGADA=E.CODCOLIGADA AND F.APLICACAO='P' AND F.CODIGO=E.FORMULAVALOR
 WHERE E.CODCOLIGADA=@COL AND E.CODIGO LIKE '21%'
 ORDER BY E.CODIGO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — 4 eventos na faixa 2xxx, 1a quinzena nos tradicionais.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Use -v COMMIT=1.';
END

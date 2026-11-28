/* ============================================================================
   CENÁRIO DE TESTE — competência 2027/01 · base RM_EXEMPLO2306
   ----------------------------------------------------------------------------
   Objetivo: plantar 11 situações com desfecho CONHECIDO de folha (hora extra,
   adicional noturno, atraso, férias, jornada parcial) para exercitar o app
   de conferência da Cátia dentro da base real, sem criar outra base.

   ISOLAMENTO
     · competência 2027/01 — vazia na base (conferido: zero linhas em 2026+)
     · nenhum funcionário criado (uso só CHAPA existente em PFUNC)
     · toda linha leva marca: PMOTMUDSAL 'ZZ' / IDMOVTEMP 900xxx
     · roda em transação com interruptor

   COMO RODAR
     ensaio (padrão, NÃO grava):
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_2027_01.sql
     aplicar:
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_2027_01.sql -v COMMIT=1

   ANTES DE APLICAR: backup verificado em D:\backup_rm\RM_EXEMPLO2306_20261128_1837.bak
   DESFAZER: limpar_cenario_2027_01.sql
============================================================================ */

:setvar COMMIT 0
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL   smallint = 1,
        @ANO   smallint = 2027,
        @MES   smallint = 1,
        @PER   smallint = 1,
        @MOTIVO varchar(2) = 'ZZ',
        @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT = 1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   0) GUARDA O CADASTRO ORIGINAL (para provar que a limpeza devolve idêntico)
-------------------------------------------------------------------------- */
PRINT '--- 0) jornada original dos 11 funcionários (ANTES) ---';
SELECT RTRIM(CHAPA) AS CHAPA, JORNADAMENSAL AS JORNADA_MIN_ANTES
  FROM PFUNC
 WHERE CODCOLIGADA = @COL
   AND RTRIM(CHAPA) IN ('00001','00002','00004','00005','00006','00007',
                        '00008','00010','00011','00021','00036')
 ORDER BY CHAPA;

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) LIMPA RESÍDUO DE EXECUÇÃO ANTERIOR (mesma competência + marca)
      Ordem inversa das FKs.
-------------------------------------------------------------------------- */
DELETE FROM PFFINANC   WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
DELETE FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099;
DELETE FROM PFHSTSAL   WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO;
DELETE FROM PFUFERIASPER WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011'
       AND FIMPERAQUIS = '2027-01-15';
DELETE FROM PFUFERIAS    WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011'
       AND FIMPERAQUIS = '2027-01-15';
DELETE FROM PFPERFF    WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
IF EXISTS (SELECT 1 FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO)
    DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO;
PRINT '1) resíduo anterior limpo';

/* --------------------------------------------------------------------------
   2) MOTIVO DA ALTERAÇÃO DE JORNADA (código curto: varchar(2))
-------------------------------------------------------------------------- */
INSERT INTO PMOTMUDSAL (CODCOLIGADA, CODCLIENTE, CODINTERNO, DESCRICAO)
VALUES (@COL, @MOTIVO, @MOTIVO, '[TESTE] Virada 5x2 220->210');
PRINT '2) motivo ' + @MOTIVO + ' criado';

/* --------------------------------------------------------------------------
   3) CADASTRO — jornada mensal em MINUTOS
        220 h = 13200   |   210 h = 12600 (virada)   |   180 h = 10800 (parcial)
      Quem fica em 220 é de propósito: representa cliente que NÃO fez a virada.
-------------------------------------------------------------------------- */
UPDATE PFUNC SET JORNADAMENSAL = 12600 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA) IN ('00002','00005','00006','00007','00010','00011');  -- 210 h
UPDATE PFUNC SET JORNADAMENSAL = 10800 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA) IN ('00021','00036');                                  -- 180 h parcial
PRINT '3) cadastro de jornada atualizado (8 funcionários)';

/* --------------------------------------------------------------------------
   4) HISTÓRICO DE JORNADA — registra a troca em 16/12/2026
      JORNADA em MINUTOS (o app normaliza por magnitude: <1000 = horas)
-------------------------------------------------------------------------- */
INSERT INTO PFHSTSAL (CODCOLIGADA, CHAPA, DTMUDANCA, MOTIVO, NROSALARIO, JORNADA, DATADEREFERENCIA, IDAUMENTO)
SELECT @COL, P.CHAPA, '2026-12-16', @MOTIVO, 1,
       CASE WHEN RTRIM(P.CHAPA) IN ('00021','00036') THEN 10800 ELSE 12600 END,
       '2026-12-16', 0
  FROM PFUNC P
 WHERE P.CODCOLIGADA = @COL
   AND RTRIM(P.CHAPA) IN ('00002','00005','00006','00007','00010','00011','00021','00036');
PRINT '4) histórico de jornada: ' + CAST(@@ROWCOUNT AS varchar) + ' linhas';

/* --------------------------------------------------------------------------
   5) PFPERFF — cabeçalho do funcionário na competência (obrigatório antes da folha)
-------------------------------------------------------------------------- */
INSERT INTO PFPERFF (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO)
SELECT @COL, CHAPA, @ANO, @MES, @PER FROM PFUNC
 WHERE CODCOLIGADA=@COL
   AND RTRIM(CHAPA) IN ('00001','00002','00004','00005','00006','00007',
                        '00008','00010','00011','00021','00036');
PRINT '5) PFPERFF: ' + CAST(@@ROWCOUNT AS varchar) + ' cabeçalhos';

/* --------------------------------------------------------------------------
   6) PONTO (AMOVFUNDIA) — é de onde o app tira HORAS_A / HORAS_B
      NUMHORAS em MINUTOS. Datas >= 16/12/2026 caem no período B.
      Horas divididas em dois dias do mês, como aconteceria de verdade.
-------------------------------------------------------------------------- */
INSERT INTO AMOVFUNDIA (CODCOLIGADA, CHAPA, DATA, CODEVE, NUMHORAS, IDMOVTEMP) VALUES
  (@COL,'00001','2027-01-08','0082', 600, 900001),  -- ITAMAR      HE50   10h
  (@COL,'00001','2027-01-22','0082', 600, 900002),  --             HE50   10h  (=20h)
  (@COL,'00002','2027-01-08','0082', 300, 900003),  -- JOAO        HE50    5h
  (@COL,'00002','2027-01-22','0082', 300, 900004),  --             HE50    5h  (=10h)
  (@COL,'00004','2027-01-08','0155',1800, 900005),  -- ADALBERTO   ADN    30h
  (@COL,'00004','2027-01-22','0155',1800, 900006),  --             ADN    30h  (=60h)
  (@COL,'00005','2027-01-08','0083', 360, 900007),  -- ALESSANDRA  HE100   6h
  (@COL,'00005','2027-01-22','0083', 360, 900008),  --             HE100   6h  (=12h)
  (@COL,'00006','2027-01-08','0155',2400, 900009),  -- FERNANDO    ADN    40h
  (@COL,'00006','2027-01-22','0155',2400, 900010),  --             ADN    40h  (=80h)
  (@COL,'00007','2027-01-08','0163',  90, 900011),  -- JOAQUIM     ATRASO 1,5h
  (@COL,'00008','2027-01-08','0083', 180, 900012),  -- ZELIA       HE100   3h
  (@COL,'00008','2027-01-22','0083', 180, 900013),  --             HE100   3h  (=6h)
  (@COL,'00010','2027-01-08','0082', 120, 900014),  -- ANTONIO G.  HE50    2h
  (@COL,'00010','2027-01-22','0082', 120, 900015),  --             HE50    2h  (=4h)
  (@COL,'00011','2027-01-22','0082', 360, 900016),  -- MARCELO     HE50    6h (férias até 19/01)
  (@COL,'00021','2027-01-08','0083', 300, 900017),  -- C.MARRONE   HE100   5h
  (@COL,'00021','2027-01-22','0083', 300, 900018),  --             HE100   5h  (=10h)
  (@COL,'00036','2027-01-08','0082', 450, 900019),  -- FABIANO     HE50  7,5h
  (@COL,'00036','2027-01-22','0082', 450, 900020);  --             HE50  7,5h  (=15h)
PRINT '6) ponto: ' + CAST(@@ROWCOUNT AS varchar) + ' batidas';

/* --------------------------------------------------------------------------
   7) FOLHA (PFFINANC) — HORA em MINUTOS, VALOR em reais
      O valor é o que o RM PAGARIA em cada situação (alguns de propósito errado).
      Conferido contra a previsão do app: prever_cenario.py
-------------------------------------------------------------------------- */
INSERT INTO PFFINANC (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO, CODEVENTO, HORA, VALOR) VALUES
  --  ERRO REAL: cadastro ficou em 220 -> RM pagou com divisor antigo
  (@COL,'00001',@ANO,@MES,@PER,'0082',1200,  435.38),
  (@COL,'00004',@ANO,@MES,@PER,'0155',3600,   31.64),
  (@COL,'00008',@ANO,@MES,@PER,'0083', 360,  370.23),
  --  CORRETO: cadastro em 210
  (@COL,'00002',@ANO,@MES,@PER,'0082', 600,   96.81),
  (@COL,'00005',@ANO,@MES,@PER,'0083', 720,  198.25),
  (@COL,'00006',@ANO,@MES,@PER,'0155',4800,   60.98),
  (@COL,'00007',@ANO,@MES,@PER,'0163',  90,    3.55),
  (@COL,'00010',@ANO,@MES,@PER,'0082', 240,  160.27),
  (@COL,'00011',@ANO,@MES,@PER,'0082', 360,  165.57),
  --  FALSO ALARME: jornada parcial 180 -> RM correto, app deve acusar errado
  (@COL,'00021',@ANO,@MES,@PER,'0083', 600,  181.33),
  (@COL,'00036',@ANO,@MES,@PER,'0082', 900,  118.80);
PRINT '7) folha: ' + CAST(@@ROWCOUNT AS varchar) + ' lançamentos';

/* --------------------------------------------------------------------------
   8) FÉRIAS do 00011 — 15 dias em janeiro/2027
      Período aquisitivo NOVO (2026/2027) + gozo. Os eventos de férias (0038,
      0040) NÃO são lançados à mão: esta base os calcula (código de cálculo próprio).
      O que interessa aqui é que o app não confunda férias com hora extra.
-------------------------------------------------------------------------- */
INSERT INTO PFUFERIAS (CODCOLIGADA, CHAPA, FIMPERAQUIS, INICIOPERAQUIS, SALDO, PERIODOABERTO, PERIODOPERDIDO)
VALUES (@COL, '00011', '2027-01-15', '2026-01-16', 0, 0, 0);
PRINT '8a) PFUFERIAS: ' + CAST(@@ROWCOUNT AS varchar);

INSERT INTO PFUFERIASPER (CODCOLIGADA, CHAPA, FIMPERAQUIS, DATAPAGTO, DATAINICIO, DATAFIM,
                          NRODIASFERIAS, SITUACAOFERIAS)
VALUES (@COL, '00011', '2027-01-15', '2027-01-02', '2027-01-05', '2027-01-19', 15, 'F');
PRINT '8b) PFUFERIASPER: ' + CAST(@@ROWCOUNT AS varchar) + ' (15 dias de gozo)';

/* --------------------------------------------------------------------------
   9) CONFERÊNCIA DENTRO DA TRANSAÇÃO — prova que gravou o esperado
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 9) o que está gravado (ainda dentro da transação) ---';
SELECT RTRIM(F.CHAPA) AS CHAPA, RTRIM(F.CODEVENTO) AS EVENTO,
       F.HORA AS MINUTOS, F.VALOR,
       P.JORNADAMENSAL/60 AS JORNADA_CAD_H,
       (SELECT SUM(D.NUMHORAS)/60.0 FROM AMOVFUNDIA D
         WHERE D.CODCOLIGADA=F.CODCOLIGADA AND D.CHAPA=F.CHAPA
           AND D.DATA >= '2027-01-01' AND D.DATA <= '2027-01-31'
           AND D.CODEVE = F.CODEVENTO) AS HORAS_PONTO
  FROM PFFINANC F
  JOIN PFUNC P ON P.CODCOLIGADA=F.CODCOLIGADA AND P.CHAPA=F.CHAPA
 WHERE F.CODCOLIGADA=@COL AND F.ANOCOMP=@ANO AND F.MESCOMP=@MES AND F.NROPERIODO=@PER
 ORDER BY F.CHAPA;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — cenário 2027/01 gravado em RM_EXEMPLO2306';
    PRINT '>>> Para desfazer: limpar_cenario_2027_01.sql -v COMMIT=1';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi gravado. Use -v COMMIT=1 para aplicar.';
END
